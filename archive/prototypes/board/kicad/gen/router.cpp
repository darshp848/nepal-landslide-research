// Small two-layer grid router with rip-up (negotiated congestion). Reads shapes and nets, writes tracks and vias.
// g++ -O2 -o router router.cpp ; ./router in.txt out.txt
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <vector>
#include <queue>
#include <map>
#include <set>
#include <string>
#include <algorithm>
#include <cstring>
#include <cstdint>
using namespace std;
const int N = 1001; const double G = 0.1;             // 100 x 100 mm, 0.1 mm grid
const double HW = 0.1, HWW = 0.25, VR = 0.3, CL = 0.17, HOLE = 0.55;
inline int id(int l, int x, int y) { return (l * N + y) * N + x; }
struct P { double x, y; };
struct Shape { int net, lay, comp; double grow; vector<P> p; };   // lay: 0 top, 1 bottom, 2 both
struct Zone { int lay; double x0, y0, x1, y1; int kind; set<int> ok; };  // kind 1 tracks, 2 vias, 3 both
static float d1[2 * N * N], d2[2 * N * N]; static short n1[2 * N * N];
static short occT[2 * N * N], occW[2 * N * N], occV[N * N]; static float hist[2 * N * N], histV[N * N];
static float distv[2 * N * N]; static int par[2 * N * N]; static int stampv[2 * N * N]; static int run_ = 0;
vector<Shape> shp; vector<Zone> zones; vector<string> name; vector<int> wide, hot; vector<int> todo; const double HOT = 0.31;
double pd(const Shape &s, double x, double y) {
    bool in = false; double best = 1e9; int n = s.p.size();
    for (int i = 0, j = n - 1; i < n; j = i++) {
        P a = s.p[j], b = s.p[i];
        if ((b.y > y) != (a.y > y) && x < (a.x - b.x) * (y - b.y) / (a.y - b.y) + b.x) in = !in;
        double dx = b.x - a.x, dy = b.y - a.y, L = dx * dx + dy * dy, t = L > 0 ? ((x - a.x) * dx + (y - a.y) * dy) / L : 0; t = max(0., min(1., t));
        best = min(best, hypot(x - a.x - t * dx, y - a.y - t * dy));
    }
    return in ? 0 : best;
}
struct Net { vector<vector<int>> comp; vector<vector<int>> paths; vector<int> vias; set<int> thin; };
vector<Net> nets;
inline float dother(int c, int net) { return n1[c] == net ? d2[c] : d1[c]; }
bool zoneBlocks(int l, double x, double y, int net, int what) {
    for (auto &z : zones) if ((z.lay == 2 || z.lay == l) && (z.kind & what) && x > z.x0 && x < z.x1 && y > z.y0 && y < z.y1 && !z.ok.count(net)) return true;
    return false;
}
static vector<uint8_t> zT, zV;                        // per net blocked cells, rebuilt for each net
void stamp(int net, int s) {
    Net &q = nets[net];     static vector<int> mark(2 * N * N, 0), markW(2 * N * N, 0), markV(N * N, 0); static int tick = 0; tick++;
    auto disc = [&](int l, int cx, int cy, double r, vector<int> &m, short *occ, bool flat) {
        int R = ceil(r / G);
        for (int y = max(0, cy - R); y <= min(N - 1, cy + R); y++) for (int x = max(0, cx - R); x <= min(N - 1, cx + R); x++)
            if ((x - cx) * (x - cx) + (y - cy) * (y - cy) < (r / G) * (r / G) - 1e-6) { int k = flat ? y * N + x : id(l, x, y); if (m[k] != tick) { m[k] = tick; occ[k] += s; } }
    };
    for (auto &p : q.paths) for (int c : p) { double hw = (wide[net] && !q.thin.count(c) ? HWW : HW) + (hot[net] ? HOT : 0); int l = c / (N * N), y = c / N % N, x = c % N;
        disc(l, x, y, hw + HW + CL, mark, occT, false); disc(l, x, y, hw + HWW + CL, markW, occW, false); disc(0, x, y, hw + VR + CL, markV, occV, true); }
    double VR = ::VR + (hot[net] ? HOT : 0); for (int c : q.vias) { int y = c / N % N, x = c % N; for (int l = 0; l < 2; l++) { disc(l, x, y, VR + HW + CL, mark, occT, false); disc(l, x, y, VR + HWW + CL, markW, occW, false); } disc(0, x, y, VR + ::VR + CL, markV, occV, true); }
}
double pres = 0.6;
static vector<uint8_t> nearpad;
bool routeNet(int net) {
    Net &q = nets[net]; q.paths.clear(); q.vias.clear(); q.thin.clear();
    // cells near own pads may be thin
    if (wide[net]) { nearpad.assign(2 * N * N, 0); for (auto &s : shp) if (s.net == net && !s.p.empty()) { double x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; for (auto &p : s.p) { x0 = min(x0, p.x); y0 = min(y0, p.y); x1 = max(x1, p.x); y1 = max(y1, p.y); }
        for (int l = 0; l < 2; l++) if (s.lay == 2 || s.lay == l) for (int y = max(0., (y0 - .9) / G); y <= min(N - 1., (y1 + .9) / G); y++) for (int x = max(0., (x0 - .9) / G); x <= min(N - 1., (x1 + .9) / G); x++) nearpad[id(l, x, y)] = 1; } }
    int m = q.comp.size(); vector<char> done(m, 0); done[0] = 1; vector<int> tree = q.comp[0];
    static vector<int> target(2 * N * N, -1); for (int i = 1; i < m; i++) for (int c : q.comp[i]) target[c] = i;
    static const int dx[8] = {1, 1, 0, -1, -1, -1, 0, 1}, dy[8] = {0, 1, 1, 1, 0, -1, -1, -1};
    bool all = true;
    for (int left = m - 1; left > 0; left--) {
        run_++; typedef pair<float, int> E; priority_queue<E, vector<E>, greater<E>> h;
        for (int c : tree) { distv[c] = 0; par[c] = -1; stampv[c] = run_; h.push({0, c}); }
        int hit = -1;
        while (!h.empty()) {
            auto [d, c] = h.top(); h.pop(); if (d > distv[c] + 1e-6) continue;
            if (target[c] > 0 && !done[target[c]]) { hit = c; break; }
            int l = c / (N * N), y = c / N % N, x = c % N; int pc = par[c]; int pdx = 9, pdy = 9; if (pc >= 0 && pc / (N * N) == l) { pdx = x - pc % N; pdy = y - pc / N % N; }
            for (int k = 0; k < 8; k++) { int X = x + dx[k], Y = y + dy[k]; if (X < 4 || Y < 4 || X > N - 5 || Y > N - 5) continue; int e = id(l, X, Y);
                bool thin = !wide[net] || nearpad[e]; double need = (thin ? HW : HWW) + CL + (hot[net] ? HOT : 0); bool own = target[e] >= 0 || stampv[e] == run_;
                if (dother(e, net) < need - 1e-6) continue; if (zT[e]) continue;
                double o = thin ? occT[e] : occW[e]; float cst = (dx[k] && dy[k] ? 1.4142f : 1.f) * (1 + hist[e]) * (1 + pres * o) + ((pdx != 9 && (pdx != dx[k] || pdy != dy[k])) ? 0.6f : 0.f); (void)own;
                float nd = d + cst; if (stampv[e] != run_ || nd < distv[e] - 1e-5) { stampv[e] = run_; distv[e] = nd; par[e] = c; h.push({nd, e}); } }
            int e = id(1 - l, x, y), f = y * N + x;
            double vn = VR + CL + (hot[net] ? HOT : 0); if (!zV[f] && dother(c, net) >= vn && dother(e, net) >= vn && !(n1[c] == net && d1[c] < VR + 0.05 && false)) {
                // a via never sits in or against a pad: solder would run into it
                bool inpad = (n1[c] == net && d1[c] < VR - 0.02) || (n1[e] == net && d1[e] < VR - 0.02);
                if (!inpad) { float nd = d + 14 * (1 + histV[f]) * (1 + pres * occV[f]); if (stampv[e] != run_ || nd < distv[e] - 1e-5) { stampv[e] = run_; distv[e] = nd; par[e] = c; h.push({nd, e}); } } }
        }
        if (hit < 0) { all = false; break; }
        done[target[hit]] = 1; for (int c : q.comp[target[hit]]) tree.push_back(c);
        vector<int> path; int c = hit;
        while (c >= 0) { if (!path.empty() && path.back() / (N * N) != c / (N * N)) { q.vias.push_back(c % (N * N)); q.paths.push_back(path); path.clear(); } path.push_back(c); tree.push_back(c); if (wide[net] && nearpad[c]) q.thin.insert(c); c = par[c]; }
        q.paths.push_back(path);
    }
    for (int i = 1; i < m; i++) for (int c : q.comp[i]) target[c] = -1;
    return all;
}
void prepZones(int net) { zT.assign(2 * N * N, 0); zV.assign(N * N, 0);
    for (auto &z : zones) if (!z.ok.count(net)) for (int l = 0; l < 2; l++) if (z.lay == 2 || z.lay == l) for (int y = max(0., ceil(z.y0 / G)); y <= min(N - 1., z.y1 / G); y++) for (int x = max(0., ceil(z.x0 / G)); x <= min(N - 1., z.x1 / G); x++) { if (z.kind & 1) zT[id(l, x, y)] = 1; if (z.kind & 2) zV[y * N + x] = 1; } }
int main(int c, char **v) {
    FILE *f = fopen(v[1], "r"); char w[64], nm[128]; map<string, int> ix;
    auto nid = [&](const char *s) { auto it = ix.find(s); if (it != ix.end()) return it->second; int k = ix.size(); ix[s] = k; name.push_back(s); wide.push_back(0); hot.push_back(0); return k; };
    while (fscanf(f, "%63s", w) == 1) {
        if (!strcmp(w, "S")) { int lay, comp, n; double g; if (fscanf(f, "%127s %d %d %lf %d", nm, &lay, &comp, &g, &n) != 5) return 2; Shape s; s.net = nid(nm); s.lay = lay; s.comp = comp; s.grow = g; for (int i = 0; i < n; i++) { P p; if (fscanf(f, "%lf %lf", &p.x, &p.y) != 2) return 2; s.p.push_back(p); } shp.push_back(s); }
        else if (!strcmp(w, "Z")) { Zone z; int k; if (fscanf(f, "%d %lf %lf %lf %lf %d %d", &z.lay, &z.x0, &z.y0, &z.x1, &z.y1, &z.kind, &k) != 7) return 2; while (k--) { if (fscanf(f, "%127s", nm) != 1) return 2; z.ok.insert(nid(nm)); } zones.push_back(z); }
        else if (!strcmp(w, "W")) { if (fscanf(f, "%127s", nm) != 1) return 2; wide[nid(nm)] = 1; }
        else if (!strcmp(w, "H")) { if (fscanf(f, "%127s", nm) != 1) return 2; hot[nid(nm)] = 1; }
        else if (!strcmp(w, "R")) { if (fscanf(f, "%127s", nm) != 1) return 2; todo.push_back(nid(nm)); }
    }
    fill(d1, d1 + 2 * N * N, 9.f); fill(d2, d2 + 2 * N * N, 9.f); fill(n1, n1 + 2 * N * N, (short)-1); nets.resize(name.size());
    vector<map<int, vector<int>>> cm(name.size());
    for (auto &s : shp) { double x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; for (auto &p : s.p) { x0 = min(x0, p.x); y0 = min(y0, p.y); x1 = max(x1, p.x); y1 = max(y1, p.y); }
        for (int y = max(0., (y0 - 1) / G); y <= min(N - 1., (y1 + 1) / G); y++) for (int x = max(0., (x0 - 1) / G); x <= min(N - 1., (x1 + 1) / G); x++) { double raw = pd(s, x * G, y * G), d = max(0., raw - s.grow); 
            for (int l = 0; l < 2; l++) if (s.lay == 2 || s.lay == l) { int k = id(l, x, y); if (raw <= 0 && s.comp >= 0) cm[s.net][s.comp].push_back(k);
                if (n1[k] == s.net) d1[k] = min(d1[k], (float)d); else if (d < d1[k]) { d2[k] = d1[k]; d1[k] = d; n1[k] = s.net; } else d2[k] = min(d2[k], (float)d); } } }
    for (size_t i = 0; i < name.size(); i++) for (auto &q : cm[i]) nets[i].comp.push_back(q.second);
    vector<int> T; for (int t : todo) if (nets[t].comp.size() > 1) T.push_back(t);
    auto span = [&](int t) { double x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; for (auto &q : nets[t].comp) for (int k : q) { double x = k % N, y = k / N % N; x0 = min(x0, x); x1 = max(x1, x); y0 = min(y0, y); y1 = max(y1, y); } return x1 - x0 + y1 - y0; };
    sort(T.begin(), T.end(), [&](int a, int b) { return span(a) < span(b); });
    int bad = 0; set<int> fail;
    for (int it = 0; it < 30; it++) {
        int moved = 0; bad = 0; fail.clear();
        for (int t : T) { bool conf = it == 0; if (!conf) { stamp(t, -1); for (auto &p : nets[t].paths) for (int k : p) if ((wide[t] && !false ? occT[k] : occT[k]) > 0) conf = true; for (int k : nets[t].vias) if (occV[k] > 0) conf = true; stamp(t, 1); if (nets[t].paths.empty()) conf = true; }
            if (!conf) continue; if (it) stamp(t, -1); prepZones(t); if (!routeNet(t)) fail.insert(t); stamp(t, 1); moved++; }
        for (int t : T) { stamp(t, -1); for (auto &p : nets[t].paths) for (int k : p) if (occT[k] > 0) { hist[k] += 0.4f; bad++; } for (int k : nets[t].vias) if (occV[k] > 0) { histV[k] += 0.6f; bad++; } stamp(t, 1); }
        printf("round %d: %d nets moved, %d conflict cells, %zu failed\n", it, moved, bad, fail.size()); fflush(stdout); if (!bad) break; pres = min(pres * 1.35, 60.);
    }
    if (bad) for (int t : T) { stamp(t, -1); set<pair<int,int>> seen; for (auto &p : nets[t].paths) for (int k : p) if (occT[k] > 0) seen.insert({k % N / 5, k / N % N / 5}); for (int k : nets[t].vias) if (occV[k] > 0) seen.insert({k % N / 5, k / N / 5}); for (auto &q : seen) printf("CONFLICT %s near %.1f %.1f\n", name[t].c_str(), q.first * .5, q.second * .5); stamp(t, 1); }
    for (int t : fail) printf("FAILED %s\n", name[t].c_str());
    FILE *o = fopen(v[2], "w"); double tot = 0; int nv = 0;
    for (int t : T) { for (auto &p : nets[t].paths) { size_t a = 0; for (size_t i = 1; i < p.size(); i++) { bool last = i + 1 == p.size(); int e = last ? 0 : (p[i + 1] - p[i]); if (last || e != p[i] - p[i - 1]) { fprintf(o, "T %s %d %.1f %.1f %.1f %.1f\n", name[t].c_str(), p[a] / (N * N), p[a] % N * G, p[a] / N % N * G, p[i] % N * G, p[i] / N % N * G); tot += hypot(p[a] % N - p[i] % N, p[a] / N % N - p[i] / N % N) * G; a = i; } } }
        for (int k : nets[t].vias) { fprintf(o, "V %s %.1f %.1f\n", name[t].c_str(), k % N * G, k / N * G); nv++; } }
    fclose(o); printf("%zu nets, %.0f mm, %d vias, %d conflicts, %zu failed\n", T.size(), tot, nv, bad, fail.size()); return bad || !fail.empty();
}
