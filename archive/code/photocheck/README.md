> **Historical project record.** AI-generated analysis or review, December 2026. The [project guide](../../README.md) records later changes and limitations.

# Blind photo check

100 patches where the radar saw slow movement (all pass both radar checks) and 100 quiet ones, shuffled. A person looks at each in ordinary satellite pictures and answers three questions without knowing which is which.

- `build_kit.py patches.csv OUT`: picks the pairs (alike in height, steepness, facing and ice, at most 40 km apart, no patch used twice, no overlapping circles, same circle size within a pair) and writes the map file, the empty answer sheet and the key. Fixed seed.
- `make_xlsx.py OUT`: answer sheet with drop-downs and a guide.
- `score.py answers.csv key.csv`: the scoring rules stand at the top. They were fixed on 24 December 2026, before anybody looked at a picture.

Checksums at that moment (SHA-256):

- score.py `591c142fd1bfa9023602b97e05e70b417e3ae6bae132721c9adc989937e1a9b8`
- key.csv `b8e6b2246427dbc7c6a1b0c51fa8a9c2b213c08477c01168c4028ff53fd09c23` (the key itself is not in the repository)
- places.kml `29badd71997f7ad5113149c15db92115c0560a7e6a1c0b5044d91200cda24277`

The check says what kind of ground the finds sit on. It never shows that a slope is safe, because nobody can see 2 cm a year in a picture.
