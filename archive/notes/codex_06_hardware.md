> **Historical project record.** AI-generated analysis or review, December 2026. The [project guide](../README.md) records later changes and limitations.

# Where I would invest

**Build a better river-monitoring network and make satellite measurements available sooner.** The biggest opportunity is collecting continuous, trustworthy observations of both dangerous and harmless events. That improves today's warning systems and gives scientists the missing data to build tomorrow's models.

I read all eight requested notes, including the corrections. I used no outside sources and ran no experiments. **[F]** means verified in those files, **[K]** established engineering knowledge, and **[E]** my estimates or proposals. Prices are approximate USD planning figures, not quotations.

## 1. Ranked opportunities

| Rank | Option and gap | Evidence, cost and likely failure |
|---|---|---|
| **1** | **Satellite-backed river stations** — WHEN, TELLING PEOPLE | [F] Swiss channel sensors recorded 19 genuine alarms out of 20. Your $217 design exists only in software. [E] $700–2,000 per equipped site. Failure comes from destruction, poor installation or detecting the flow too late. |
| **2** | **Shared international collapse database** — WHERE, WHEN | [F] Station software caught 13/15 familiar large events but only 6/17 new ones. [E] $100k–500k/year for a maintained benchmark. Include harmless movement, earthquakes, quiet periods, raw signals and instrument outages. Failure comes from incomplete records and biased labels. |
| **3** | **Faster public radar delivery** — WHEN | [F] NISAR offsets indicating roughly 60 cm movement were public 36 hours before Langtang. The observation itself was nearly seven days old. [E] $1–10M agency pilot for priority downlink and ground processing. Failure comes from infrequent observations or no measurable precursor. |
| **4** | **Recover movement from difficult radar images** — WHERE, WHEN | [F] Existing pixel matching and two-frequency processing recovered roughly 54 cm where conventional processing suggested almost zero. [E] $30k–150k research project. Failure occurs when snow changes completely between images or terrain hides the surface. |
| **5** | **Commission repeat observations from tilted orbits** — WHERE, WHEN | [F] One commercial constellation could reduce unseen steep terrain from about 18% to below 2%. ICEYE-X53 potentially sees 58% of the scar daily. Actual acquisitions are unverified. [E] $100k–1M/year regional pilot. Short wavelengths lose track of changing snow. |
| **6** | **Drone-placed GNSS and vibration sensors** — WHERE, WHEN | [K] Precision positioning and drone deployment already exist. [E] $500–3,000 per instrument plus flights. Worth reconsidering on shortlisted slopes. A dropped instrument may measure its own settling or moving snow rather than rock. |
| **7** | **Radar corner reflectors or powered transponders** — WHERE | [K] Both provide identifiable radar targets. [E] $100–1,000 passive, $2,000–10,000 active, before installation. They need stable attachment, correct orientation and visibility. Burial, movement of the mounting itself and unchanged satellite revisit times limit their value. |
| **8** | **Dedicated tilted-orbit, long-wavelength radar constellation** — WHERE, WHEN | [K] Existing missions demonstrate the individual technologies. [E] $500M–3B programme. Combine diagonal views, frequent repeat passes and onboard change detection. Antenna size, power, orbital repeat accuracy and false detections could defeat it. |

I would reopen slope instrumentation selectively. The recheck found that widespread installation accounted for much of the apparent benefit previously attributed to satellite selection.

## 2. Where satellite communication helps

**River sensor → local radio → elevated gateway → satellite → monitoring centre → public warning.**

Keep a separate direct radio path to nearby sirens.

| Parameter | Estimated range [E] |
|---|---:|
| Short-message satellite modem | $250–700 |
| Subscription and modest traffic | $15–100/month |
| Clear-sky message delivery | 10–90 seconds |
| Obstructed sky or repeated attempts | Minutes to complete failure |
| Transmitting power | 5–15 W peak |
| Average power with occasional messages | 0.05–0.5 W |

Iridium-type short-burst services already exist [K]. Actual Nepal valley delivery reliability, regulatory availability and pricing remain **unknown**.

Send timestamps, alarm status, location, battery health and compressed measurements. Store full waveforms locally for later retrieval.

Satellite communication helps when mobile towers or cables fail. It cannot improve detection, see through mountains, guarantee people receive warnings or recover lost evacuation time.

[F] At measured detection reliability, even a one-minute alarm prevented only about **3% of modelled deaths**, including earlier loudspeakers.

## 3. Two projects I would choose

### University team — six-month river station

**Budget [E]** $4,000–8,000 for three prototypes and one satellite gateway.

**Block diagram** — Ground geophone → low-noise amplifier → digitiser → microcontroller ← noncontact water-level radar → local storage and LoRa → battery-backed gateway → cellular and satellite links. Solar charging throughout.

**Hardest problem:** distinguishing dangerous flows from trucks, thunderstorms, ordinary floods and earthquakes without waiting too long for confirmation.

**Bench test:** Replay recorded vibration and water-level signals. Interrupt power and communications. Inject sensor failures and measure every delay.

**Field test:** Instrument a permitted, accessible Texas creek from a safe bank. Record ordinary storms, passing vehicles and controlled vibration tests. Use silent test notifications.

**Proposed pass:** Detect at least 90% of withheld representative flow recordings, deliver 95% of clear-sky test messages within 90 seconds and survive seven sunless days.

**Stop:** More than one false alarm per station-month after tuning. Six months cannot establish operational safety.

### Government or space agency — priority NISAR delivery

Reserve acquisition, downlink and processing capacity for selected mountain corridors. Release displacement estimates and quality flags within **six hours**. Start with ground processing before investing in onboard computing.

## 4. What to test in the next 14 hours

| Test | Open data and kill criterion [E] |
|---|---|
| **Satellite gateway feasibility** | Combine Copernicus 30 m terrain, CelesTrak Iridium orbits and the proposed river sites. Calculate sky obstruction and contact gaps. Reject direct satellite installation wherever more than 5% of simulated messages must wait over two minutes for visibility. Test elevated relays next. |
| **Faster radar delivery** | Replay public NISAR GOFF offsets and publication timestamps for Langtang, Chamar and available independent failures, alongside matched ordinary slopes. Simulate six-hour delivery using frozen thresholds. Drop the expansion proposal if it creates no additional actionable early detections at an acceptable false-alert rate. Too few failures means undecided. |

**My recommendation:** Build the river station as a scientific recorder as well as an alarm prototype. Its most enduring contribution may be the synchronized, labelled measurements that future detection models currently lack.
