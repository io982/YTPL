"""
Housekeeping: clearing temp folders left by earlier runs, and surviving text
that the console or the system code page cannot handle.

Both come from real runs: a killed run left 134 temp folders behind, and a
track with a Korean title made ffmpeg print bytes that the system code page
could not decode, which killed subprocess's reader thread mid-download.
"""
import http.cookiejar
import os
import subprocess
import sys
import time

import imageio_ffmpeg
import pytest

import YTPL


# --- temp folders ----------------------------------------------------------

@pytest.fixture
def temp_root(tmp_path, monkeypatch):
    monkeypatch.setattr(YTPL.tempfile, 'gettempdir', lambda: str(tmp_path))
    return tmp_path


def _aged(path, minutes):
    past = time.time() - minutes * 60
    os.utime(path, (past, past))


def test_stale_temp_folders_are_removed(temp_root):
    old = temp_root / (YTPL.TEMP_PREFIX + 'old')
    old.mkdir()
    (old / 'audio.webm').write_bytes(b'x' * 100)
    _aged(old, 60)

    assert YTPL.clean_stale_temp_dirs(older_than_minutes=10) == 1
    assert not old.exists()


def test_a_fresh_temp_folder_is_left_alone(temp_root):
    """
    It may belong to a run that is working right now.
    """
    fresh = temp_root / (YTPL.TEMP_PREFIX + 'fresh')
    fresh.mkdir()

    assert YTPL.clean_stale_temp_dirs(older_than_minutes=10) == 0
    assert fresh.exists()


def test_other_folders_are_not_touched(temp_root):
    other = temp_root / 'pip-build-something'
    other.mkdir()
    _aged(other, 600)

    assert YTPL.clean_stale_temp_dirs(older_than_minutes=10) == 0
    assert other.exists()


def test_files_named_like_temp_folders_are_ignored(temp_root):
    stray = temp_root / (YTPL.TEMP_PREFIX + 'file.txt')
    stray.write_text('not a folder', encoding='utf-8')
    _aged(stray, 600)

    assert YTPL.clean_stale_temp_dirs(older_than_minutes=10) == 0
    assert stray.exists()


def test_cleaning_a_temp_root_that_cannot_be_listed(monkeypatch):
    """
    No temp directory to read is not a reason to stop before downloading.
    """
    monkeypatch.setattr(YTPL.tempfile, 'gettempdir',
                        lambda: os.path.join('no', 'such', 'place'))

    assert YTPL.clean_stale_temp_dirs() == 0


def test_downloads_use_the_known_prefix():
    """
    The sweep finds folders by this prefix, so the two have to agree.
    """
    import inspect
    assert 'prefix=TEMP_PREFIX' in inspect.getsource(YTPL.download_audio)


# --- text the console cannot encode ---------------------------------------

class _Console:
    """
    A stand-in for sys.stdout with a chosen encoding, so the console's own
    limits can be reproduced without one.
    """
    def __init__(self, encoding):
        self.encoding = encoding
        self.written = []

    def write(self, text):
        self.written.append(text)
        return len(text)

    def flush(self):
        pass

    @property
    def text(self):
        return ''.join(self.written)


def test_console_safe_replaces_unencodable_characters(monkeypatch):
    """
    A Korean track title on a cp866 console: print would raise, and from
    outside the per-track error handling, so the whole run would end over a
    track that downloaded perfectly well.
    """
    monkeypatch.setattr(YTPL.sys, 'stdout', _Console('cp866'))

    assert YTPL._console_safe('Artist (가수) Some Song') == 'Artist (??) Some Song'


def test_console_safe_leaves_text_it_can_encode(monkeypatch):
    monkeypatch.setattr(YTPL.sys, 'stdout', _Console('utf-8'))

    assert YTPL._console_safe('Artist (가수)') == 'Artist (가수)'


def test_console_safe_without_a_known_encoding(monkeypatch):
    monkeypatch.setattr(YTPL.sys, 'stdout', _Console(None))

    assert YTPL._console_safe('plain ascii') == 'plain ascii'


def test_console_safe_with_a_nonsense_encoding(monkeypatch):
    monkeypatch.setattr(YTPL.sys, 'stdout', _Console('not-an-encoding'))

    assert YTPL._console_safe('Artist (가수)') == 'Artist (??)'


def test_status_line_survives_an_unencodable_title(monkeypatch):
    """
    The status line and the per-track line both go through the console, so
    both have to cope with a title it cannot represent.
    """
    console = _Console('cp866')
    monkeypatch.setattr(YTPL.sys, 'stdout', console)

    YTPL._status('[64/426] Artist (가수)')
    YTPL._line('[64/426] Artist (가수) -> 1 file')

    assert '??' in console.text
    assert '가' not in console.text


# --- text the system code page cannot decode -------------------------------

def test_subprocess_output_is_decoded_as_utf8():
    assert YTPL.SUBPROCESS_TEXT['encoding'] == 'utf-8'
    assert YTPL.SUBPROCESS_TEXT['errors'] == 'replace'


def test_ffmpeg_output_with_a_korean_title_is_readable(tmp_path):
    """
    The real failure: ffmpeg echoes the title it finds, and decoding that with
    the system code page raised inside subprocess's reader thread. Losing that
    output is not cosmetic - silencedetect's findings are parsed out of it.
    """
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    media = tmp_path / 'korean.mp3'
    subprocess.run([ffmpeg, '-f', 'lavfi', '-i', 'sine=frequency=440:duration=1',
                    '-metadata', "title=Artist (가수)", '-y', str(media)],
                   capture_output=True, check=True)

    result = subprocess.run([ffmpeg, '-i', str(media), '-f', 'null', '-'],
                            **YTPL.SUBPROCESS_TEXT)

    assert 'Artist' in result.stderr


def test_silence_detection_reads_output_of_a_file_with_a_korean_title(tmp_path):
    """
    The same file, through the function that actually parses ffmpeg's output.
    """
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    media = tmp_path / 'korean.wav'
    # Two seconds of tone, two of silence, two of tone.
    parts = []
    for i, src in enumerate(('sine=frequency=440:duration=2:sample_rate=8000',
                             'anullsrc=r=8000:cl=mono',
                             'sine=frequency=660:duration=2:sample_rate=8000')):
        piece = tmp_path / f'{i}.wav'
        subprocess.run([ffmpeg, '-f', 'lavfi', '-i', src, '-t', '2',
                        '-ar', '8000', '-ac', '1', '-y', str(piece)],
                       capture_output=True, check=True)
        parts.append(piece)
    listing = tmp_path / 'list.txt'
    listing.write_text(''.join(f"file '{p.name}'\n" for p in parts), encoding='utf-8')
    subprocess.run([ffmpeg, '-f', 'concat', '-safe', '0', '-i', str(listing),
                    '-metadata', "title=Artist (가수)",
                    '-ar', '8000', '-ac', '1', '-y', str(media)],
                   capture_output=True, check=True)

    pauses = YTPL._run_silencedetect(str(media), '-30dB', 0.8)

    assert len(pauses) == 1                   # the gap was found, output intact


# --- checking a machine the program was not set up on ---------------------

@pytest.mark.parametrize('older, newer', [
    ('2026.07.04', '2026.08.19'),
    ('2026.8.19', '2026.12.1'),
    ('2025.12.8', '2026.1.29'),
])
def test_version_comparison(older, newer):
    assert YTPL._version_tuple(older) < YTPL._version_tuple(newer)


def test_an_unparsable_version_is_not_called_old():
    """
    An odd build must not be reported as too old on no evidence.
    """
    assert YTPL._version_tuple('some-dev-build') >= \
        YTPL._version_tuple(YTPL.MIN_YTDLP_VERSION)


def test_check_passes_on_a_working_machine(monkeypatch, capsys):
    monkeypatch.setattr(YTPL, 'node_is_usable', lambda *a, **k: True)

    assert YTPL.check_environment() is True
    assert 'Everything a download needs is here' in capsys.readouterr().out


def test_check_reports_a_missing_solver(monkeypatch, capsys):
    """
    The single most likely difference between one machine and another: the
    solver is a dependency added after the first machine was set up.
    """
    monkeypatch.setitem(sys.modules, 'yt_dlp_ejs', None)
    monkeypatch.setattr(YTPL, 'node_is_usable', lambda *a, **k: True)

    assert YTPL.check_environment() is False
    out = capsys.readouterr().out
    assert 'yt-dlp-ejs  MISSING' in out
    assert '403' in out
    assert 'pip install -r requirements.txt' in out


def test_check_reports_an_old_ytdlp(monkeypatch, capsys):
    monkeypatch.setattr(YTPL.yt_dlp.version, '__version__', '2026.07.04')
    monkeypatch.setattr(YTPL, 'node_is_usable', lambda *a, **k: True)

    assert YTPL.check_environment() is False
    assert 'TOO OLD' in capsys.readouterr().out


def test_check_reports_missing_node(monkeypatch, capsys):
    monkeypatch.setattr(YTPL, 'node_is_usable', lambda *a, **k: False)

    assert YTPL.check_environment() is False
    out = capsys.readouterr().out
    assert 'Node.js     MISSING' in out
    assert 'nodejs.org' in out
    assert 'install Node.js' in out


def test_check_flag_exists():
    assert YTPL.build_parser().parse_args(['--check']).check is True
    assert YTPL.build_parser().parse_args([]).check is False


# --- cookies ---------------------------------------------------------------
#
# A machine YouTube has rate-limited is asked to "sign in to confirm you're not
# a bot", and cookies from a signed-in browser are the way past it.

# A jar with one cookie in it, in the Netscape format a browser extension
# exports: domain, subdomains, path, secure, expiry, name, value.
NETSCAPE_JAR = chr(10).join([
    '# Netscape HTTP Cookie File',
    '.youtube.com' + chr(9) + 'TRUE' + chr(9) + '/' + chr(9) + 'TRUE'
    + chr(9) + '9999999999' + chr(9) + 'PREF' + chr(9) + 'f1=50000000',
    '',
])

@pytest.fixture
def captured_opts(monkeypatch):
    """
    Stands in for yt-dlp, recording the options it was built with and then
    failing, so option-building can be checked without a network.
    """
    seen = {}

    class FakeYDL:
        def __init__(self, opts):
            seen.update(opts)
            # The real one builds a jar on construction, and cookies held in
            # memory are injected into it afterwards; '__jar__' is where a test
            # can see what arrived.
            self.cookiejar = http.cookiejar.CookieJar()
            seen['__jar__'] = self.cookiejar

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def extract_info(self, url, download=False):
            raise RuntimeError('stopped once the options were built')

    monkeypatch.setattr(YTPL.yt_dlp, 'YoutubeDL', FakeYDL)
    return seen


def test_no_cookies_unless_they_are_asked_for(args_factory):
    assert YTPL.cookie_opts_from_args(args_factory()) == {}


def _cookie(name, domain, value='x'):
    """
    One cookie, as a browser's jar holds it.
    """
    return http.cookiejar.Cookie(
        0, name, value, None, False, domain, bool(domain),
        domain.startswith('.'), '/', False, False, None, True, None, None, {})


def _jar(*cookies):
    jar = http.cookiejar.CookieJar()
    for cookie in cookies:
        jar.set_cookie(cookie)
    return jar


def test_a_browser_spec_becomes_the_tuple_ytdlp_wants():
    assert YTPL.parse_cookie_browser('Chrome:Profile 2') == (
        'chrome', 'Profile 2', None, None)
    assert YTPL.parse_cookie_browser('firefox') == ('firefox', None, None, None)


def test_an_unknown_browser_is_refused():
    with pytest.raises(ValueError) as caught:
        YTPL.parse_cookie_browser('netscape')

    assert 'chrome' in str(caught.value)      # the message lists what does work


def test_only_youtubes_cookies_are_taken_from_a_profile():
    """
    A browser profile holds every site you are signed in to. Only YouTube's are
    needed, so the rest never enter this program.
    """
    jar = _jar(_cookie('VISITOR_INFO1_LIVE', '.youtube.com'),
               _cookie('PREF', 'www.youtube.com'),
               _cookie('VISITOR_PRIVACY_METADATA', '.googlevideo.com'),
               _cookie('SESSION', '.mybank.example'),
               _cookie('SID', '.google.com'))

    taken = {c.name for c in YTPL.youtube_cookies(jar)}

    assert taken == {'VISITOR_INFO1_LIVE', 'PREF', 'VISITOR_PRIVACY_METADATA'}


def test_a_lookalike_domain_is_not_youtube():
    """
    'notyoutube.com' ends with the same letters; matching has to be on label
    boundaries, not on the end of the string.
    """
    jar = _jar(_cookie('a', 'notyoutube.com'), _cookie('b', 'youtube.com.evil.example'))

    assert YTPL.youtube_cookies(jar) == []


def test_a_guest_session_is_told_apart_from_an_account():
    """
    The distinction the user asked about: a browser that has only visited
    YouTube carries no credential, and there is no account behind it to ban.
    """
    guest = YTPL.youtube_cookies(_jar(_cookie('VISITOR_INFO1_LIVE', '.youtube.com'),
                                      _cookie('PREF', '.youtube.com')))
    assert YTPL.describe_cookies(guest) == (
        '2 YouTube cookie(s) - a guest session, with no account signed in')

    signed_in = guest + [_cookie('LOGIN_INFO', '.youtube.com')]
    assert 'signed-in account session' in YTPL.describe_cookies(signed_in)

    assert 'no YouTube cookies' in YTPL.describe_cookies([])


def test_the_browser_is_not_handed_to_ytdlp_as_a_whole_profile(args_factory):
    """
    yt-dlp's own cookiesfrombrowser takes the entire jar, so it is deliberately
    not used; the cookies are read and narrowed here instead.
    """
    args = args_factory(cookies_from_browser='chrome')

    assert 'cookiesfrombrowser' not in YTPL.cookie_opts_from_args(args)


def test_the_cookies_are_injected_into_the_download(captured_opts, monkeypatch):
    """
    They go into the jar yt-dlp has already built, never to a temp file: a
    credential written to disk would outlive a crash.
    """
    monkeypatch.setattr(YTPL, '_node_checked', True)
    monkeypatch.setattr(YTPL, '_cookie_jar',
                        [_cookie('VISITOR_INFO1_LIVE', '.youtube.com')])

    with pytest.raises(Exception):
        YTPL.download_audio('https://example.invalid/watch?v=x')

    assert 'cookiefile' not in captured_opts
    assert 'cookiesfrombrowser' not in captured_opts
    assert [c.name for c in captured_opts['__jar__']] == ['VISITOR_INFO1_LIVE']


def test_a_cookie_file_has_to_exist(args_factory, tmp_path):
    """
    A typo in the path would otherwise look exactly like YouTube refusing the
    cookies it was handed.
    """
    jar = tmp_path / 'cookies.txt'

    with pytest.raises(ValueError) as caught:
        YTPL.cookie_opts_from_args(args_factory(cookies=str(jar)))
    assert 'not found' in str(caught.value)

    jar.write_text(NETSCAPE_JAR, encoding='utf-8')
    assert YTPL.cookie_opts_from_args(args_factory(cookies=str(jar))) == {
        'cookiefile': str(jar)}


def test_a_cookie_file_with_no_cookies_in_it_is_refused(args_factory, tmp_path):
    """
    Measured, not guessed: a video that downloaded fine with no cookies at all
    answered 403 when it was handed a jar holding only its header line. An empty
    export is a likely mistake and a confusing one, so it is caught here.
    """
    jar = tmp_path / 'empty.txt'
    jar.write_text('# Netscape HTTP Cookie File' + chr(10) + chr(10),
                   encoding='utf-8')

    with pytest.raises(ValueError) as caught:
        YTPL.cookie_opts_from_args(args_factory(cookies=str(jar)))

    assert 'no cookies' in str(caught.value)


def test_a_jar_is_read_past_its_comments(tmp_path):
    jar = tmp_path / 'jar.txt'
    jar.write_text(NETSCAPE_JAR, encoding='utf-8')
    assert YTPL.jar_is_empty(str(jar)) is False

    bare = tmp_path / 'bare.txt'
    bare.write_text('', encoding='utf-8')
    assert YTPL.jar_is_empty(str(bare)) is True


def test_an_unreadable_jar_says_so(tmp_path):
    """
    A folder where a file was expected, which is what a half-finished export
    leaves behind.
    """
    (tmp_path / 'jar.txt').mkdir()

    with pytest.raises(ValueError) as caught:
        YTPL.jar_is_empty(str(tmp_path / 'jar.txt'))

    assert 'cannot be read' in str(caught.value)


def test_a_download_hands_the_cookies_to_ytdlp(captured_opts, monkeypatch):
    """
    Collecting them from the command line and then not passing them on would
    look identical from outside until a download failed.
    """
    monkeypatch.setattr(YTPL, '_node_checked', True)

    with pytest.raises(Exception):
        YTPL.download_audio('https://example.invalid/watch?v=x',
                            cookies={'cookiesfrombrowser': ('chrome', None, None, None)})

    assert captured_opts['cookiesfrombrowser'] == ('chrome', None, None, None)


def test_listing_a_playlist_sends_the_cookies_too(captured_opts, monkeypatch):
    """
    The listing is a request to YouTube like any other and meets the same bot
    check, so cookies attached to downloads alone would leave the playlist
    unlistable.
    """
    monkeypatch.setattr(YTPL, '_cookie_opts', {'cookiefile': 'jar.txt'})

    with pytest.raises(Exception):
        YTPL.fetch_playlist_entries('https://example.invalid/playlist?list=PL1')

    assert captured_opts['cookiefile'] == 'jar.txt'


def test_the_cookie_flags_exist():
    args = YTPL.build_parser().parse_args(['--cookies-from-browser', 'edge'])
    assert args.cookies_from_browser == 'edge'
    assert YTPL.build_parser().parse_args([]).cookies is None


# --- PO token providers ----------------------------------------------------
#
# A provider plugin answers YouTube's bot check with no account involved, which
# makes it the one fix for a rate-limited address that costs nothing in
# privacy. --check reports it so it does not have to be guessed at.

@pytest.fixture
def fake_registry(monkeypatch):
    """
    A provider registry whose contents survive the call.

    po_token_providers() asks yt-dlp to load its plugins first, and that
    repopulates the real registry - which undid a plain monkeypatch the moment a
    provider was installed here for real. Found that way, not by reading.
    """
    import yt_dlp.plugins
    from yt_dlp.extractor.youtube.pot._registry import _pot_providers

    monkeypatch.setattr(yt_dlp.plugins, 'load_all_plugins', lambda: None)

    def _hold(names):
        monkeypatch.setattr(_pot_providers, 'value',
                            {name: object() for name in names})

    return _hold


def test_providers_are_listed_when_a_plugin_is_installed(fake_registry):
    fake_registry(['BgUtilScript', 'BgUtilHTTP'])

    assert YTPL.po_token_providers() == ['BgUtilHTTP', 'BgUtilScript']


def test_no_providers_is_an_empty_list_not_a_failure(fake_registry):
    """
    Told apart from 'cannot tell', because the two deserve different words: one
    is something to install, the other is nothing to act on.
    """
    fake_registry([])

    assert YTPL.po_token_providers() == []


def test_a_registry_that_moved_is_reported_as_unknown(monkeypatch):
    """
    The registry is yt-dlp's own internal, so a future version may move it.
    That must read as 'cannot tell', never as 'nothing installed'.
    """
    import yt_dlp.plugins

    def _gone():
        raise AttributeError('the registry moved')

    monkeypatch.setattr(yt_dlp.plugins, 'load_all_plugins', _gone)

    assert YTPL.po_token_providers() is None


def test_check_reports_an_installed_provider(monkeypatch, capsys):
    monkeypatch.setattr(YTPL, 'po_token_providers', lambda: ['BgUtilScript'])
    monkeypatch.setattr(YTPL, 'node_is_usable', lambda *a, **k: True)

    YTPL.check_environment()

    assert 'PO tokens   BgUtilScript  ok' in capsys.readouterr().out


def test_a_missing_provider_does_not_fail_the_check(monkeypatch, capsys):
    """
    Optional, so it is reported and then not held against the machine: most
    videos download without one.
    """
    monkeypatch.setattr(YTPL, 'po_token_providers', lambda: [])
    monkeypatch.setattr(YTPL, 'node_is_usable', lambda *a, **k: True)

    assert YTPL.check_environment() is True
    out = capsys.readouterr().out
    assert 'PO tokens   no provider plugin' in out
    assert 'Everything a download needs is here' in out


# --- the YouTube client ----------------------------------------------------

def test_no_client_is_chosen_unless_asked(captured_opts, monkeypatch):
    """
    yt-dlp picks clients that need no PO token at all, and does it well. The
    choice is only worth taking away from it once YouTube starts asking.
    """
    monkeypatch.setattr(YTPL, '_node_checked', True)

    with pytest.raises(Exception):
        YTPL.download_audio('https://example.invalid/watch?v=x', player_client='')

    assert 'extractor_args' not in captured_opts


def test_the_player_client_reaches_ytdlp(captured_opts, monkeypatch):
    """
    Verified live as well: with the client set, the log shows the bgutil script
    generating a gvs PO Token, which never happens on the default clients.
    """
    monkeypatch.setattr(YTPL, '_node_checked', True)

    with pytest.raises(Exception):
        YTPL.download_audio('https://example.invalid/watch?v=x',
                            player_client=YTPL.POT_CLIENT)

    assert captured_opts['extractor_args'] == {
        'youtube': {'player_client': [YTPL.POT_CLIENT]}}


def test_the_client_falls_back_to_the_run_wide_choice(captured_opts, monkeypatch):
    monkeypatch.setattr(YTPL, '_node_checked', True)
    monkeypatch.setattr(YTPL, '_player_client', 'tv')

    with pytest.raises(Exception):
        YTPL.download_audio('https://example.invalid/watch?v=x')

    assert captured_opts['extractor_args'] == {'youtube': {'player_client': ['tv']}}


def test_the_player_client_flag_exists():
    assert YTPL.build_parser().parse_args([]).player_client is None
    args = YTPL.build_parser().parse_args(['--player-client', 'mweb'])
    assert args.player_client == 'mweb'


def test_the_bot_check_hint_names_the_client():
    """
    A provider plugin that is installed but never asked for a token is no help,
    so the advice has to carry both halves.
    """
    assert 'pot-provider' in YTPL.BOT_CHECK_HINT
    assert f'--player-client {YTPL.POT_CLIENT}' in YTPL.BOT_CHECK_HINT
