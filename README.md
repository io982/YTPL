# YTPL - YouTube To PlayList converter

<div align="center">
<pre>
      _____                _____                    _____                    _____  
     |\    \              /\    \                  /\    \                  /\    \ 
     |:\____\            /::\    \                /::\    \                /::\____\
     |::|   |            \:::\    \              /::::\    \              /:::/    /
     |::|   |             \:::\    \            /::::::\    \            /:::/    / 
     |::|   |              \:::\    \          /:::/\:::\    \          /:::/    /  
     |::|   |               \:::\    \        /:::/__\:::\    \        /:::/    /   
     |::|   |               /::::\    \      /::::\   \:::\    \      /:::/    /    
     |::|___|______        /::::::\    \    /::::::\   \:::\    \    /:::/    /     
     /::::::::\    \      /:::/\:::\    \  /:::/\:::\   \:::\____\  /:::/    /      
    /::::::::::\____\    /:::/  \:::\____\/:::/  \:::\   \:::|    |/:::/____/       
   /:::/~~~~/~~         /:::/    \::/    /\::/    \:::\  /:::|____|\:::\    \       
  /:::/    /           /:::/    / \/____/  \/_____/\:::\/:::/    /  \:::\    \      
 /:::/    /           /:::/    /                    \::::::/    /    \:::\    \     
/:::/    /           /:::/    /                      \::::/    /      \:::\    \    
\::/    /            \::/    /                        \::/____/        \:::\    \   
 \/____/              \/____/                          ~~               \:::\    \  
                                                                         \:::\    \ 
                                                                          \:::\____\
                                                                           \::/    /
                                                                            \/____/ 
</pre>
</div>

A Python script that downloads audio from a YouTube video and splits it into
separate tracks.

**By default it splits by silence gaps in the audio and ignores the video's
chapters and description.** The reason: on mixes and compilations, author
timestamps usually mark large blocks rather than individual tracks - a
108-minute mix with five "Sector I-V" chapters would be cut into five 20-minute
files, each containing several tracks. Metadata is used only when you ask for it
explicitly with `--from-description`.

## Features

- Downloads audio from YouTube via yt-dlp
- **Splits by silence gaps between tracks by default (`silencedetect`)**
- Recursive threshold lowering: starts at 1.5 s pauses and goes down to 0.8 s
  while any piece is still longer than `--max-segment`; whatever stays too long
  is split evenly by that length (`--max-segment 0` turns that last resort off)
- Short tracks are merged into their neighbour (`--min-segment`), so no stray
  fragments
- **Chapters and description timestamps on demand (`--from-description`)**:
  YouTube chapters first, then description regexes, then page HTML
- Manual timestamps (`--timestamps 145,325`)
- **Playlists**: a `list=` URL offers the whole playlist or just the one
  video; every track is then checked for pauses the same way
- **Full log file** (`ytpl.log`) with yt-dlp's own output and tracebacks
- Timestamp formats: `&t=145s`, `?t=2m25s`, `=1102s` in URLs, `MM:SS`, `HH:MM:SS`
- Splits into MP3 segments with ffmpeg, sanitized filenames
- Timestamp validation (invalid/overlapping ones are skipped)
- Logging, temporary-file cleanup, ffmpeg availability check
- pytest test suite

## Requirements

- Python 3.8+
- yt-dlp
- requests
- beautifulsoup4
- imageio-ffmpeg (includes ffmpeg)
- Node.js - recommended: yt-dlp uses it to decrypt YouTube URLs, otherwise
  downloads are throttled and time out
- yt-dlp-ejs - YouTube's JS challenge solver; without it downloads fail with
  HTTP 403
- yt-dlp 2026.8.19 or newer - 2026.07 answered 403 on every download
- pytest - only to run the tests

## Installation

```bash
pip install -r requirements.txt
```

Node.js is needed too and is not a Python package: get it from
<https://nodejs.org>. For the tests, `pip install -r requirements-dev.txt`.

## Usage

Interactive (asks for the URL and the mode; `Enter` keeps the default):

```bash
python YTPL.py
```

Or double-click `YTPL.bat` (Windows).

Non-interactive:

```bash
python YTPL.py "https://www.youtube.com/watch?v=VIDEO_ID"
```

Passing a URL as an argument runs the default mode without any questions.

### Options

| Option | Meaning |
| --- | --- |
| `-d`, `--from-description` | force timestamps from chapters/description instead of silence analysis (aliases: `--desc`, `--chapters`) |
| `-t`, `--timestamps 145,325` | your own cut points in seconds |
| `--silence` | explicitly select the default mode |
| `--check` | report what this machine has and what is missing, then exit |
| `--playlist` | for a `list=` URL, take every track without asking |
| `--no-playlist` | for a `list=` URL, take only the video it points at |
| `--overwrite` | re-download playlist tracks that are already on disk |
| `--attempts 3` | tries per track before it counts as failed |
| `--sleep 5` | seconds to wait between tracks, which keeps a long run under YouTube's rate limit; 0 turns it off |
| `--max-failures 5` | end the run after this many failures in a row; 0 never gives up |
| `--min-free 500` | stop rather than leave the disk with less than this many MB; 0 turns the check off |
| `--log-file PATH` | where to write the log (default `ytpl.log`) |
| `--no-log-file` | do not write a log file |
| `-v`, `--verbose` | debug output on the console, and yt-dlp's own |
| `--remote-components ejs:github` | let yt-dlp fetch the JS challenge solver at run time |
| `--player-client mweb` | extract with this YouTube client instead of letting yt-dlp choose; `mweb` is what puts an installed PO token provider to work |
| `--cookies-from-browser chrome` | read YouTube cookies from a browser on this machine; the answer to "sign in to confirm you're not a bot" |
| `--cookies FILE` | read cookies from a `cookies.txt` file in Netscape format instead |
| `--noise 40dB` | how quiet counts as silence (default `-40dB`; the minus sign may be omitted, or use `--noise=-40dB`) |
| `--min-silence 1.5` | starting pause-length threshold, seconds |
| `--floor 0.8` | lowest pause-length threshold, seconds |
| `--max-segment 900` | a piece longer than this is re-read at a lower threshold and, failing that, cut where no pause was; 0 means only ever cut at a real pause |
| `--min-segment 15` | minimum track length; shorter pieces are merged into the neighbour |

Examples:

```bash
python YTPL.py "https://youtu.be/VIDEO_ID" --from-description
python YTPL.py "https://youtu.be/VIDEO_ID" --min-segment 60 --max-segment 420
python YTPL.py "https://youtu.be/VIDEO_ID" -t 0,185,420,735
```

## Playlists

A URL carrying a `list=` parameter points into a playlist. YTPL then offers a
choice:

```
This URL belongs to a playlist: "Essential NewRetroWave Vocal Jams" (426 tracks).
  [Enter] - download the whole playlist
  o       - only the video the URL points at
```

Use `--playlist` or `--no-playlist` to answer in advance. A **non-interactive
run takes only the single video** unless `--playlist` is given: a few hundred
tracks should never start downloading unattended.

**The whole playlist is listed, not just the part a browser shows.** The web
page loads around 200 items and fetches more as you scroll, but yt-dlp walks
that pagination itself, so a 429-entry playlist comes back complete in a few
seconds. The listing is flat (no per-video metadata), which is what keeps it
that fast. Deleted and private entries come back without a title; they are
counted and skipped.

Each track is then processed exactly like a single video, so the pauses inside
it are analysed the same way. Everything lands in one folder named after the
playlist:

```
Essential_NewRetroWave_Vocal_Jams/
  001-Sun_City_-_Restless_Heart.mp3
  002-Thought_Beings_-_Sky_High_0001.mp3
  002-Thought_Beings_-_Sky_High_0002.mp3
  003-Subject_Sue_-_Details_in_the_Dark.mp3
```

Each file is numbered by the track's place in the playlist, so the folder sorts
in playlist order in any file manager; the width follows the count, so 426
tracks are `001` to `426`. The `_0001` on the second track is a segment number,
and it only appears when a track was actually split.

A track already on disk is skipped, so a stopped run resumes where it left off;
`--overwrite` downloads it again. Files from earlier versions are brought up to
this layout on the next run - moved out of their per-track subfolders and
numbered - so nothing is downloaded twice.

### Disk space

Before it starts, the run adds up the durations in the listing and says what
that will cost against the free space:

```
426 tracks -> Essential_NewRetroWave_Vocal_Jams/
About 3.3 GB needed, 113.7 GB free
```

The rate behind it, 32 KB a second, was measured on real tracks and comes to
about 109 MB per hour of audio. If the estimate does not fit, the run says so
and asks before starting. Free space is then checked again before every track,
and the run stops rather than leave the disk with less than `--min-free` (500
MB by default) on it - an estimate made at the start cannot know what else
fills the disk meanwhile.

Each track gets `--attempts` tries, 3 by default. This is not padding: YouTube
hands out a different player client on each extraction and some of them answer
403 on the media URL, so the second go at the very same track usually just
works. A track that fails every attempt does not stop the run - but
`--max-failures` in a row does, because downloads that stop working stay
broken, and there is nothing to be gained from putting another 400 tracks
through the same failure.

### While it runs

The console keeps one status line plus a line per finished track, and the
detail goes to the log file:

```
Playlist: Essential NewRetroWave Vocal Jams
426 tracks -> Essential_NewRetroWave_Vocal_Jams/
About 3.3 GB needed, 113.7 GB free
Keys: [p] pause   [s] stop after this track   [Ctrl+C] stop now

[3/426] 423 left | downloading: Subject Sue - Details in the Dark
```

That last line is written over, not added to, so several hundred tracks do not
leave several hundred lines behind; it reads `done: <track> -> 2 files` as each
one lands. Only what is worth keeping gets a line of its own: a failure, a
pause, a stop, and the summary. The full list is in the log.

| Key | Effect |
| --- | --- |
| `p` | pause after the current track, `p` again to carry on |
| `s` or `q` | stop after the current track |
| `Ctrl+C` | stop now; the track in progress is rolled back |

A key pressed during a download is acknowledged on the spot - `[s] stop
requested - finishing this track first` - and acted on when that track
finishes, which is the point: stopping half way through would leave a
part-written track behind.

If the console window is closed, the run stops at the next track rather than
carrying on without it: a closed window takes the ffmpeg and node subprocesses
with it, and a run that does not notice spends the rest of the playlist
failing at everything.
A file named `STOP` next to the program does the same as `s`, for when the
console cannot be reached. Either way the summary says where it stopped, and
running the same command again carries on from there.

### One file per track

A track is only ever cut where the audio really does go quiet. Two defaults
decide what "quiet" means, and both were set from tracks that were being cut
when they should not have been:

- `--noise -40dB`. At the old `-30dB` a soft musical passage counted as a gap:
  one 9-minute track had seven of them at `-30dB` and none at all at `-40dB`,
  and was coming out as three files.
- `--max-segment 900`. A piece longer than this is cut where no pause was
  found, which is for a mix recorded as one unbroken stretch. At the old five
  minutes a 5:28 song with no internal pause whatsoever was cut in half for
  nothing.

If a track still comes out in pieces, `--min-segment` longer than any track
keeps it whole, and `--max-segment 0` stops anything being cut where no pause
was found:

```bash
python YTPL.py "<url>" --playlist --min-segment 600
```

A mix whose gaps are noisy rather than silent needs the opposite: `--noise 30dB`
makes the detection less fussy again.

## Logging

Every run writes its own log file, named after the moment it started:

```
logs/ytpl-20261018-172847.log
```

So one file is one session - nothing is appended to a shared log, and the file
you want to read or send is exactly the run you just made. `--log-file` takes
another path and expands strftime placeholders of its own
(`--log-file "run-%Y%m%d.log"` gives one file per day); `--no-log-file` switches
the file off.

The console stays readable while the file records everything at DEBUG: the environment banner (Python, platform, yt-dlp
and ffmpeg versions), yt-dlp's own messages, the resolved format, and full
tracebacks. A console line like

```
ERROR - Download failed for https://...: HTTP Error 403: Forbidden
```

has its whole traceback and the yt-dlp exchange that led to it in the file.
`-v` additionally shows the debug lines on the console and asks yt-dlp for its
own debug output.

## Mode priority

1. `--timestamps` - your own values; they override everything.
2. `--from-description` - chapters -> description -> page HTML. If there are no
   timestamps there, falls back to silence analysis.
3. Default - silence analysis; metadata is not read at all.

## Output

Files are saved in a folder named after the video title:
`{video_title}/{video_title}_{segment_number:04d}.mp3`

For example: `My_Video/My_Video_0001.mp3`, `My_Video/My_Video_0002.mp3`

## Tests

```bash
pip install pytest
python -m pytest
```

The suite needs neither the network nor YouTube: the download is stubbed and the
test audio is generated locally with ffmpeg. It covers timestamp parsing, the
silence algorithm (gaps, threshold lowering, hard splitting, short-piece
merging), mode selection and the actual ffmpeg splitting.

## Checking a machine

The same URL downloads on one machine and fails on another, and the three
things that decide it are invisible until something breaks. This says which:

```bash
python YTPL.py --check
```

```
Python      3.13.1  on Windows-10-10.0.19045-SP0
yt-dlp      2026.12.12  ok
yt-dlp-ejs  installed  ok
PO tokens   BgUtilHTTP, BgUtilScriptDeno, BgUtilScriptNode  ok
Node.js     ok
ffmpeg      9.0.2-essentials_build-www.gyan.dev  ok
Disk        81.5 GB free here
Console     cp1251  (titles in other alphabets will print as '?', which is harmless)

Everything a download needs is here.
```

Anything missing is named, with what to do about it. Run this first wherever
downloads fail.

## When YouTube asks you to prove you are not a bot

Seen for real: one machine downloaded a video while another, with a *newer*
yt-dlp, the solver installed and Node present, failed on the same link. Its log
said

```
Unable to download webpage: HTTP Error 429: Too Many Requests
ERROR: [youtube] VIDEO_ID: Sign in to confirm you're not a bot.
```

Nothing is wrong with that machine, and `--check` will rightly say so. YouTube
counts requests per address: a guest session is served roughly 300 videos an
hour (about 1000 page and player requests), and past that it stops serving
anonymous ones. A long playlist run, a shared or mobile network or a VPN gets
there quickly.

Four ways out, best first. Cookies are last on purpose.

**1. Wait.** An hour or two usually clears it, and nothing needs changing or
installing.

**2. Pace the next run.** YTPL waits `--sleep` seconds between tracks, 5 by
default, which is the gap yt-dlp recommends for YouTube. Raise it on a long
playlist, and nothing has to be fixed afterwards:

```bash
python YTPL.py "PLAYLIST_URL" --playlist --sleep 10
```

Five seconds a track costs 35 minutes on a 426-track playlist that takes 30
hours to download. It is the cheapest insurance here.

**3. Install a PO token provider plugin.** A proof-of-origin token is what the
check actually wants, and a provider generates one **with no account and no
cookies at all**. This was set up and verified end to end; it takes two parts.

The plugin, which hands tokens to yt-dlp:

```bash
pip install bgutil-ytdlp-pot-provider
```

And the generator that makes them, which is Node, not Python. Node 22 or newer
is needed - the same Node the challenge solver already uses. Clone it to the
default location, where the plugin looks without being told:

```bash
git clone --depth 1 --branch 2.0.2 https://github.com/Brainicism/bgutil-ytdlp-pot-provider.git ~/bgutil-ytdlp-pot-provider
cd ~/bgutil-ytdlp-pot-provider/server && npm ci && npx tsc
```

Match the branch to the plugin version `pip` installed. `--check` then reports
what yt-dlp can see:

```
PO tokens   BgUtilHTTP, BgUtilScriptDeno, BgUtilScriptNode  ok
```

**That line alone does not mean a token is ever used.** By default yt-dlp picks
clients that need none, so the provider sits idle. To put it to work, name the
client yt-dlp recommends pairing with it:

```bash
python YTPL.py "https://youtu.be/VIDEO_ID" --player-client mweb
```

With `-v`, a run that really used one says so:

```
[youtube] [pot:bgutil:script-node] Generating a gvs PO Token for mweb client via bgutil script
[debug] [youtube] VIDEO_ID: Retrieved a gvs PO Token for mweb client
```

There is also an HTTP-server mode, which is faster when many tokens are needed;
see [the provider's README](https://github.com/Brainicism/bgutil-ytdlp-pot-provider).
Without it you will see one warning per download that `127.0.0.1:4416` could not
be reached - harmless, and it goes to the log rather than the console: the
script mode is tried next and works. yt-dlp's
[PO Token Guide](https://github.com/yt-dlp/yt-dlp/wiki/PO-Token-Guide) explains what
the tokens are. Note that a token does not lift an address-level block, so this
fixes the check, not a hard rate limit.

**4. Cookies, as a last resort.**

```bash
python YTPL.py "https://youtu.be/VIDEO_ID" --cookies-from-browser chrome
```

Firefox, Edge, Brave, Chromium, Opera, Vivaldi, Whale and Safari work too, and
a profile can be named: `--cookies-from-browser "chrome:Profile 2"`.
Chrome-like browsers lock their cookie database while they run, so close the
browser first. A `cookies.txt` exported by a browser extension works as well,
via `--cookies`.

**Signed in or not makes all the difference.** A browser that has only visited
YouTube, never logged in, holds a *guest session*: cookies such as
`VISITOR_INFO1_LIVE` and `YSC` that identify a visitor, not a person. There is
no account behind them, nothing to be banned, and nothing to leak. A browser
signed in to an account holds that account's session instead, which is a
credential in the full sense.

YTPL says which of the two it took, every run:

```
Cookies: 6 YouTube cookie(s) - a guest session, with no account signed in
```

Measured: a guest session, taken from a plain visit to youtube.com with no
account anywhere, downloaded a 39-minute album and split it into 5 tracks. So
if you are not signed in on that machine, `--cookies-from-browser` costs you
nothing and may be all you need.

**Only YouTube's cookies are read.** A browser profile holds every site you are
signed in to, and yt-dlp's own `--cookies-from-browser` takes the whole jar.
YTPL reads the jar, keeps the cookies for `youtube.com`, `youtube-nocookie.com`
and `googlevideo.com`, and leaves the rest where they are: they never enter the
program. They are held in memory and never written to a file, so nothing
outlives a crash. The log records that cookies were used and how many, never
their values. If the browser is open, close it first - Chrome-like browsers hold
their cookie database locked, and YTPL says so when that is what happened.

Why an account is still last:

- **YouTube may ban an account used this way.** That is
  [its own documentation's warning](https://github.com/yt-dlp/yt-dlp/wiki/Extractors#exporting-youtube-cookies),
  not a guess. A guest session has no account to ban.
- **Public videos do not need an account.** yt-dlp's own guidance is that
  account cookies are for content that requires one: private playlists,
  age-restricted videos, members-only uploads.

If you do use them, use a throwaway account rather than your own, and export
from a private window that you then close, so YouTube never rotates the session
out from under the file. An empty jar is refused with a reason: a file holding
only its header line made a video that downloads fine with no cookies at all
answer 403.

## Why not just ask YouTube for access?

A fair question, and the answer is that the program already does - that is what
the PO token above is. What it cannot do is register as an official client,
because there is nothing to register for:

- **The YouTube Data API does not serve media.** An API key gets you titles,
  playlists and chapters; audio and video streams are not part of it, by
  design. Nothing you can apply for grants a download.
- **OAuth sign-in used to work with yt-dlp and no longer does.** YouTube
  stopped it;
  [yt-dlp's wiki says so outright](https://github.com/yt-dlp/yt-dlp/wiki/Extractors#logging-in-with-oauth)
  and points at cookies instead.

So the only route to the audio is the one the web player itself uses, and that
is how the player identifies itself: a visitor session plus a proof-of-origin
token. A PO token provider produces exactly that, with no account - which is why
it sits above cookies in the list, and why cookies are a fallback rather than
the mechanism.

## When every download fails with HTTP 403

This was seen for real: a 426-track playlist run where every single track
answered `HTTP Error 403: Forbidden`. Two separate things were missing, and
both had to be fixed.

**1. The JS challenge solver.** YouTube requires its `n` challenge to be
solved, which needs Node.js *and* a solver script. Node alone is not enough;
without the script the log shows

```
n challenge solving failed: Some formats may be missing.
```

**2. A current yt-dlp.** With the solver installed the challenge warning went
away, but 403 persisted on yt-dlp 2026.07.04. The same track downloaded
normally on 2026.08.19, so `requirements.txt` sets that as the floor.

Both are covered by

```bash
pip install -r requirements.txt --upgrade
```

The solver's presence is checked at startup and reported in the log, and every
403 is answered with what to install, so neither has to be guessed at again.
Instead of installing the solver, yt-dlp can be allowed to fetch one at run
time with `--remote-components ejs:github`; that downloads and runs code from
an external source while the program works, so it is off by default.

## Error Handling

- `--from-description` with no timestamps in metadata falls back to silence analysis
- No cut points at all: the audio is kept as a single file (and a
  non-interactive run does not hang waiting for an answer)
- Invalid URLs and missing dependencies are reported clearly
- Timestamps are validated; invalid and overlapping ones are skipped
- Temporary files are cleaned up on exit and on error
- ffmpeg availability is checked before processing

## Changelog of the latest version

- **Playlist support**: a `list=` URL offers the whole playlist or the single
  video; the whole listing is enumerated (not only the ~200 items a browser
  shows), unavailable entries are skipped, finished tracks are skipped on a
  rerun, and a failing track does not stop the run
- **Fixed: a `list=` URL used to crash**, because yt-dlp returned the playlist
  rather than the video and the result has no `duration` field. Single-video
  downloads now pass `noplaylist`
- **Logging**: one full-detail log file per run under `logs/`, named after the
  start of the session, with the environment banner, yt-dlp's own output routed
  into the log, tracebacks in the file and one line on the console, plus
  `--log-file` / `--no-log-file` / `-v`
- **Greeting banner** on startup; a terminal narrower than 84 columns gets a
  plain title line instead of wrapped art
- **A missing JS challenge solver is now reported** at startup and on every 403,
  instead of leaving hundreds of tracks to fail without a stated reason;
  `--remote-components` allows a remote one
- **Fixed: a wedged `node --version` could hang the whole run.** Node is probed
  once with a timeout, and the run carries on without the runtime if it does
- **Cookies**: `--cookies-from-browser` and `--cookies` get a rate-limited
  machine past "sign in to confirm you're not a bot"; the hint on failure says
  so, and an empty cookie jar is refused rather than silently causing 403s
- **Colour codes no longer reach the log file**, where yt-dlp's red `ERROR:`
  prefix read as garbage wrapped around every error
- **A run paces itself**: `--sleep` seconds between tracks, 5 by default, which
  is what keeps a long playlist under YouTube's ~300 videos an hour for a guest
  session. The wait is shown and answers `p` and `s` like anything else
- **`--check` reports PO token provider plugins**, which answer a bot check with
  no account involved, and `--player-client mweb` is what actually puts one to
  work - by default yt-dlp chooses clients that need no token, so an installed
  provider would otherwise sit idle
- **Browser cookies are narrowed to YouTube** rather than handed over as a whole
  profile, held in memory rather than written to a file, and every run says
  whether what it took is a guest session or a signed-in account
  not answer
- **No more prompt when there is nothing to cut.** A track without internal
  pauses is the normal case for a single song, the audio is already downloaded
  by then, and the question crashed a run whose stdin was at EOF (never mind
  asking it 426 times during a playlist)
- **Fixed: every failed download leaked its temporary folder** - the caller
  never received the path, so nothing cleaned it up. One failed playlist run
  had left 134 of them behind
- **`requirements.txt` / `requirements-dev.txt`** instead of a pip line in the
  README
- **One folder per playlist**, not per track; files from the old layout are
  moved up on the next run so nothing is downloaded twice
- **A quiet console**: a status line with the total, what is left and the
  current track, a line per finished track, and everything else in the log
- **Pause and stop**: `p`, `s`/`q`, `Ctrl+C` or a `STOP` file, all at a track
  boundary, with the track in progress rolled back and the summary saying
  where to carry on from
- **Each track is retried** (`--attempts`), because YouTube answers 403 on
  some of its own player clients and the next try lands on a working one
- **A run that has stopped working now gives up** (`--max-failures`) instead
  of putting hundreds of tracks through the same failure
- **Fixed: ffmpeg's progress meter was printed over the console's own output**
  during the conversion to mp3
- **Playlist files are numbered** by their place in the playlist
  (`001-Track.mp3`), and a track that was not split no longer carries a
  pointless segment number; files from earlier runs are renamed to match
- **Disk space is estimated** from the listing before the run and checked
  before every track, so a playlist stops instead of filling the disk
- **Temp folders left by earlier runs are swept at startup.** Each download
  cleans up after itself, but a killed run cannot - one had left 134 of them
- **Fixed: output from ffmpeg was decoded with the system code page**, which
  raised on a track with a Korean title and killed subprocess's reader thread
  mid-run. Since silencedetect's findings are parsed out of that output, a
  track could also have been left unsplit without a word
- **Fixed: a title the console cannot encode would have ended the whole run**
  from outside the per-track error handling
- **A pause is now unmissable** on the console and recorded in the log
- **`--check` reports what a machine is missing**, for the machine the
  program was not set up on
- **Key presses are acknowledged as they happen**, during a download rather
  than silently at the end of one
- **The console no longer grows a line per track**; the progress line is
  written over
- **Fixed: a 5:28 song with no pause in it was cut in half** merely for being
  longer than the old five-minute `--max-segment`; the default is 15 minutes
  now and `0` turns that last resort off
- **Fixed: quiet music counted as a gap.** `--noise` defaults to `-40dB`
  instead of `-30dB`, which stops soft passages splitting a track
- **Fixed: closing the console window ended the run with a traceback** out of
  a print; the run now stops cleanly and says why

- **Silence analysis is now the default; chapters and description are used only
  with `--from-description`**
- **Command-line interface**: URL and mode can be passed as arguments, so the
  script can run non-interactively; `YTPL.bat` forwards its arguments
- **Fixed: audio shorter than `--max-segment` (5 minutes) was not split at all,
  even with obvious gaps between tracks** - the first pass at the starting
  threshold now always runs
- `--noise` accepts a value without the minus sign (argparse would otherwise
  read `-30dB` as a flag)
- pytest test suite
- UTF-8 console code page in `YTPL.bat`, so video titles with non-ASCII
  characters print correctly on Windows
