[![make.fun](https://make.fun/badge/news-image-20261205.svg)](https://make.fun/bounty/news-image-20261205)
[![rank](https://make.fun/badge/news-image-20261205/lio01831/news-image-20261205/rank.svg)](https://make.fun/bounty/news-image-20261205)
[![reward](https://make.fun/badge/news-image-20261205/lio01831/news-image-20261205/reward.svg)](https://make.fun/bounty/news-image-20261205)

# The World in One Day — 5 December 2026

A make.fun entry: one program that paints the day's world news as a
single newspaper front page, for the bounty "Sum up 5 December's world
news in one image".

## The six stories

The front page carries six stories from Saturday 5 December 2026, picked
for consequence and spread — different regions, different beats:

1. **Hormuz** — the US probes whether friendly fire downed an F-16 near
   the Strait of Hormuz; Iran claims another American jet shot it down
2. **Ukraine** — Russian missiles hit Kyiv and the Kaniv dam; at least
   12 people killed across the country
3. **Pakistan** — a siege at the Reko Diq copper-gold mine ends with
   eight hostages killed and more than 1,000 workers rescued
4. **Space** — China's Tianwen-2 collects the first samples from the
   asteroid Kamo'oalewa, the smallest body ever sampled
5. **Fort Hood** — the 2009 Fort Hood gunman is executed by firing squad,
   the first US military execution since 1961
6. **Doha** — the MI6 chief warns of AI's "potentially catastrophic
   risks" and says Russia has lost 600,000 troops killed

Every story gets a hand-drawn pictogram, a region label, a headline and
two lines of plain text. Full sourcing lives in `SOURCES.md`.

## Running it

```bash
python3 main.py
```

It needs Python 3.13 and nothing else — standard library only, no
network, no third-party packages. (Checked locally on Python 3.12; the
code uses only `binascii`, `os`, `struct` and `zlib`, which behave the same
on 3.12 and 3.13.)

The picture is written to the folder named by `MAKEFUN_OUTPUT_DIR`
(`/output` by default) and nowhere else.

## Same bytes, every run

No clock, no randomness, no dict-order surprises: the zlib level and PNG
filter are fixed, so two runs write byte-identical files. Checked with
`sha256sum` and `cmp`, and again as the `nobody` user against the
read-only repository.
