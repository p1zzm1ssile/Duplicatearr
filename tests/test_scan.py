import os
import shutil
import subprocess

import pytest
from PIL import Image

import utils.config as config
from core import media
from core.scanner import Scanner
from core.store import Store

pytestmark = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")


def video(path, source="testsrc", size="320x240", seconds=12, codec="libx264"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"{source}=size={size}:rate=24",
                    "-f", "lavfi", "-i", "sine=f=440", "-t", str(seconds), "-c:v", codec, "-preset", "ultrafast",
                    "-c:a", "aac", "-ac", "2", path], check=True)


def picture(path, size, colour_shift=0):
    image = Image.new("RGB", (60, 90))
    for x in range(60):
        for y in range(90):
            image.putpixel((x, y), ((x * 4 + colour_shift) % 256, (y * 3) % 256, (x * y) % 256))
    image.resize(size).save(path)


@pytest.fixture(scope="module")
def library(tmp_path_factory):
    root = tmp_path_factory.mktemp("lib")
    movies, tv = str(root / "movies"), str(root / "tv")
    # The same film twice: a bigger copy, and a smaller one in a folder named differently, linked by its .nfo
    video(f"{movies}/Dune (2021) {{tmdb-438631}}/Dune (2021) 2160p.mkv", size="640x480")
    video(f"{movies}/Dune Part One (2021)/Dune.Part.One.2021.1080p.mp4", size="320x240")
    with open(f"{movies}/Dune Part One (2021)/movie.nfo", "w") as f:
        f.write('<movie><uniqueid type="tmdb">438631</uniqueid></movie>')
    with open(f"{movies}/Dune Part One (2021)/Dune.Part.One.2021.1080p.en.srt", "w") as f:
        f.write("1\n00:00:01,000 --> 00:00:02,000\nhi\n")
    # Same name, different picture: a mislabelled file
    video(f"{movies}/Heat (1995)/Heat (1995).mkv", source="testsrc")
    video(f"{movies}/Heat (1995) copy/Heat.1995.mkv", source="mandelbrot")
    # Editions and disc parts aren't duplicates to remove
    video(f"{movies}/Aliens (1986)/Aliens (1986).mkv", seconds=10)
    video(f"{movies}/Aliens (1986)/Aliens (1986) {{edition-Directors Cut}}.mkv", seconds=12)
    video(f"{movies}/Old (1990)/Old cd1.mkv", seconds=4)
    video(f"{movies}/Old (1990)/Old cd2.mkv", source="smptebars", seconds=4)
    # A hardlink is one file, not two
    video(f"{movies}/Solo (2018)/Solo (2018).mkv", seconds=4)
    os.makedirs(f"{movies}/Solo (2018) linked")
    os.link(f"{movies}/Solo (2018)/Solo (2018).mkv", f"{movies}/Solo (2018) linked/Solo (2018).mkv")
    # Identical trailers, and the same poster twice
    video(f"{movies}/Dune (2021) {{tmdb-438631}}/Trailers/Trailer 1.mkv", seconds=3)
    shutil.copy(f"{movies}/Dune (2021) {{tmdb-438631}}/Trailers/Trailer 1.mkv",
                f"{movies}/Dune (2021) {{tmdb-438631}}/Trailers/Trailer 1 (copy).mkv")
    picture(f"{movies}/Dune (2021) {{tmdb-438631}}/poster.jpg", (600, 900))
    picture(f"{movies}/Dune (2021) {{tmdb-438631}}/folder.jpg", (300, 450))
    picture(f"{movies}/Dune (2021) {{tmdb-438631}}/fanart.jpg", (300, 450), colour_shift=128)
    picture(f"{movies}/Dune (2021) {{tmdb-438631}}/poster (1).jpg", (300, 450))
    # Copies under names players look for are on purpose
    picture(f"{movies}/Heat (1995)/poster.jpg", (600, 900))
    picture(f"{movies}/Heat (1995)/folder.jpg", (300, 450))
    picture(f"{movies}/Heat (1995)/Heat (1995)-poster.jpg", (300, 450))
    # An episode stored twice
    video(f"{tv}/The Show (2019)/Season 01/The Show - S01E01 - Pilot.mkv", size="640x480")
    video(f"{tv}/The Show (2019)/Season 01/The.Show.S01E01.720p.mp4", size="320x240")
    video(f"{tv}/The Show (2019)/Season 01/The Show - S01E02.mkv", source="mandelbrot", seconds=4)
    # Openings, endings and specials without episode numbers aren't films
    video(f"{tv}/The Show (2019)/NC/OP.mkv", seconds=3)
    video(f"{tv}/The Show (2019)/NC/ED.mkv", source="mandelbrot", seconds=3)
    video(f"{tv}/The Show (2019)/Specials/The Show - Special 01.mkv", seconds=3)
    video(f"{tv}/The Show (2019)/Specials/The Show - Special 02.mkv", source="mandelbrot", seconds=3)
    # A show's poster saved as folder.jpg, poster.jpg and under the show's own name is on purpose
    picture(f"{tv}/The Show (2019)/The Show (2019).jpg", (600, 900))
    picture(f"{tv}/The Show (2019)/poster.jpg", (600, 900))
    picture(f"{tv}/The Show (2019)/folder.jpg", (300, 450))
    # Two specials Sonarr files under the same episode number
    video(f"{tv}/The Show (2019)/Season 02/The Show S02E01 Christmas Special.mkv", seconds=4)
    video(f"{tv}/The Show (2019)/Season 02/The Show S02E01 Homesick.mkv", source="mandelbrot", seconds=4)
    # Episodes named in words, in a season folder named S05: each is a different episode
    video(f"{tv}/A Touch of Frost/S05/A Touch of Frost Season 05 Episode 01 - Penny for the Guy 720p.mkv", seconds=4)
    video(f"{tv}/A Touch of Frost/S05/A Touch of Frost Season 05 Episode 02 - House Calls 720p.mkv",
          source="mandelbrot", seconds=5)
    return movies, tv


@pytest.fixture
def scanner(library, tmp_path, monkeypatch):
    config.update({"libraries": ", ".join(library), "compare_frames": True, "check_images": True, "recycle_days": 7})
    s = Scanner(Store(str(tmp_path / "test.db")))
    tracked = {"the show (2019)/season 02/the show s02e01 christmas special.mkv": "Sonarr",
               "the show (2019)/season 02/the show s02e01 homesick.mkv": "Sonarr"}
    monkeypatch.setattr(s, "tracked_files", lambda series_folders=(): tracked)
    s.scan()
    return s


def groups(scanner):
    return {g["title"]: g for g in scanner.results()["groups"]}


def test_finds_the_same_film_in_two_folders(scanner):
    dune = groups(scanner)["Dune (2021)"]
    assert dune["verdict"] == "same"
    keep = [f for f in dune["files"] if f["suggest"] == "keep"]
    assert len(keep) == 1 and keep[0]["height"] == 480  # the bigger copy
    remove = [f for f in dune["files"] if f["suggest"] == "remove"]
    assert len(remove) == 1 and remove[0]["path"].endswith("1080p.mp4")


def test_a_mislabelled_film_is_not_ticked(scanner):
    heat = groups(scanner)["Heat (1995)"]
    assert heat["verdict"] == "different"
    assert all(f["suggest"] == "" for f in heat["files"])


def test_editions_parts_and_hardlinks_are_left_alone(scanner):
    g = groups(scanner)
    assert g["Aliens (1986)"]["verdict"] == "editions"
    assert not [f for f in g["Aliens (1986)"]["files"] if f["suggest"] == "remove"]
    assert "Old (1990)" not in g
    assert "Solo (2018)" not in g


def test_finds_an_episode_stored_twice(scanner):
    episode = groups(scanner)["The Show S01E01"]
    assert episode["kind"] == "episode" and episode["verdict"] == "same"
    assert "The Show S01E02" not in groups(scanner)


def test_identical_extras_and_pictures(scanner):
    g = groups(scanner)
    extra = g["Extra in Dune (2021)"]
    assert len(extra["files"]) == 2
    assert os.path.basename(next(f["path"] for f in extra["files"] if f["suggest"] == "keep")) == "Trailer 1.mkv"
    pictures = g["Picture in Dune (2021)"]
    names = sorted(os.path.basename(f["path"]) for f in pictures["files"])
    assert names == ["folder.jpg", "poster (1).jpg", "poster.jpg"]  # not the fanart
    assert not [f for f in pictures["files"] if f["suggest"] == "remove"]
    assert "Picture in Heat (1995)" not in g


def test_episodes_named_in_words_are_episodes():
    assert media.episodes_in("A Touch of Frost Season 05 Episode 01 - Penny for the Guy 720p.mkv") == [(5, 1)]
    assert media.episodes_in("Show.Series.2.Ep.10.mkv") == [(2, 10)]
    assert media.episodes_in("Episode 04 - No Other Love.mkv", "S05") == [(5, 4)]
    assert media.episodes_in("E07.mkv", "Season 2") == [(2, 7)]
    assert media.episodes_in("Episode 04.mkv", "Extras") == []
    assert media.episodes_in("Dune (2021).mkv") == []


def test_different_episodes_in_a_season_folder_are_not_grouped(scanner):
    g = groups(scanner)
    assert "S05" not in g
    assert "A Touch of Frost S05E01" not in g and "A Touch of Frost S05E02" not in g


def test_artwork_named_after_its_folder_is_on_purpose(scanner):
    assert "Picture in The Show (2019)" not in groups(scanner)


def test_two_files_sonarr_tracks_are_not_duplicates(scanner):
    assert "The Show S02E01" not in groups(scanner)


def test_videos_beside_a_series_are_not_films(scanner):
    g = groups(scanner)
    films = [f["path"] for x in g.values() if x["kind"] == "movie" for f in x["files"]]
    assert films and not [p for p in films if "The Show" in p or "Touch of Frost" in p]


def test_remove_a_copy_and_restore_it(scanner):
    dune = groups(scanner)["Dune (2021)"]
    smaller = next(f["path"] for f in dune["files"] if f["suggest"] == "remove")
    subtitle = smaller.replace(".mp4", ".en.srt")
    with pytest.raises(ValueError, match="At least one copy"):
        scanner.recycle(dune["id"], [f["path"] for f in dune["files"]])

    assert "Moved 1 copy" in scanner.recycle(dune["id"], [smaller])
    assert not os.path.exists(smaller) and not os.path.exists(subtitle)
    assert "Dune (2021)" not in groups(scanner)
    _, history = scanner.store.history()
    assert history[0]["state"] == "recycled" and media.RECYCLE_NAME in history[0]["recycled"]
    assert history[0]["sidecars"][0][0] == subtitle

    scanner.restore(history[0]["id"])
    assert os.path.exists(smaller) and os.path.exists(subtitle)
    assert scanner.store.history()[1][0]["state"] == "restored"


def test_recycled_files_are_emptied_after_the_set_days(scanner, monkeypatch):
    heat = groups(scanner)["Heat (1995)"]
    path = heat["files"][1]["path"]
    scanner.recycle(heat["id"], [path])
    recycled = scanner.store.history()[1][0]["recycled"]
    import time
    monkeypatch.setattr(time, "time", lambda: 10 ** 11)
    scanner.purge()
    assert not os.path.exists(recycled)
    assert scanner.store.history()[1][0]["state"] == "purged"


def test_identical_files_of_any_type(tmp_path, monkeypatch):
    movies, array = tmp_path / "movies", tmp_path / "array"
    blob = os.urandom(3 << 20)
    for p, data in [
        (array / "downloads" / "film.iso", blob),
        (array / "backups" / "film (copy).iso", blob),
        (array / "backups" / "other.iso", blob[:-1] + bytes([blob[-1] ^ 1])),  # same size, last byte differs
        (array / "appdata" / "plex" / "film.iso", blob),  # skipped folder
        (array / ".hidden" / "film.iso", blob),  # hidden folder
        (array / "isos" / "tiny-a.txt", b"x" * 100),  # under the size limit
        (array / "isos" / "tiny-b.txt", b"x" * 100),
        (movies / "Notes" / "film.iso", blob),  # in a library
    ]:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    os.link(array / "downloads" / "film.iso", array / "downloads" / "film-hardlink.iso")

    config.update({"libraries": str(movies), "check_all_files": True, "other_folders": str(array),
                   "skip_folders": "appdata, system", "min_file_mb": 1, "check_images": True, "recycle_days": 7})
    s = Scanner(Store(str(tmp_path / "test.db")))
    monkeypatch.setattr(s, "tracked_files", lambda series_folders=(): {})
    s.scan()
    files = [g for g in s.results()["groups"] if g["kind"] == "file"]
    assert len(files) == 1
    paths = [f["path"] for f in files[0]["files"]]
    assert len(paths) == 3
    assert paths[0] == str(movies / "Notes" / "film.iso")  # the library copy is suggested to keep
    assert {os.path.basename(p) for p in paths[1:]} <= {"film.iso", "film-hardlink.iso", "film (copy).iso"}
    assert not [f for f in files[0]["files"] if f["suggest"] == "remove"]  # nothing ticked
    assert files[0]["reclaimable"] == 3 << 20  # the hardlinked copy frees nothing

    # A removed copy goes to a recycle folder in its own share, so it stays on the same disk
    copy = str(array / "backups" / "film (copy).iso")
    s.recycle(files[0]["id"], [copy])
    assert not os.path.exists(copy)
    recycled = s.store.history()[1][0]["recycled"]
    assert recycled.startswith(str(array / "backups" / media.RECYCLE_NAME))

    # Off by default: nothing outside films, episodes, extras and pictures is listed
    config.update({"check_all_files": False})
    s.scan()
    assert not [g for g in s.results()["groups"] if g["kind"] == "file"]


def test_a_file_that_changed_since_the_scan_is_left_alone(scanner):
    dune = groups(scanner)["Dune (2021)"]
    smaller = next(f["path"] for f in dune["files"] if f["suggest"] == "remove")
    with open(smaller, "ab") as f:  # Radarr upgraded it in place, say
        f.write(b"upgraded")
    message = scanner.recycle(dune["id"], [smaller])
    assert "Moved 0 copies" in message and "changed since the scan" in message
    assert os.path.exists(smaller)


def test_episodes_with_the_same_name_in_different_shows_are_told_apart():
    from core.scanner import owned_key, tracked_by
    tracked = {owned_key("/tv/Show A", "/tv/Show A/Season 1/S01E01.mkv", "Season 1/S01E01.mkv"): "Sonarr"}
    assert tracked_by(tracked, "/data/media/tv/Show A/Season 1/S01E01.mkv") == "Sonarr"
    assert tracked_by(tracked, "/data/media/tv/Show B/Season 1/S01E01.mkv") == ""
    # Without relativePath, and with a series that has no season folders
    tracked = {owned_key("/tv/Show C/", "/tv/Show C/Show C - S01E01.mkv"): "Sonarr 4K",
               owned_key("/movies/Dune (2021)", "/movies/Dune (2021)/Dune.mkv"): "Radarr"}
    assert tracked_by(tracked, "/tv/Show C/Show C - S01E01.mkv") == "Sonarr 4K"
    assert tracked_by(tracked, "/films/Dune (2021)/Dune.mkv") == "Radarr"
    assert tracked_by(tracked, "/films/Dune (2021) 4K/Dune.mkv") == ""


def test_a_second_radarr_and_sonarr_are_asked_too(scanner, monkeypatch):
    from core import scanner as scanner_module

    class Fake:
        def __init__(self, label, answers):
            self.label, self.answers, self.posted = label, answers, []

        def call(self, method, path, body=None):
            if method == "POST":
                self.posted.append(body)
                return None
            return self.answers[path]

    radarr = Fake("Radarr", {"/movie": [{"id": 1, "path": "/movies/Dune (2021)",
                                        "movieFile": {"path": "/movies/Dune (2021)/Dune.mkv", "relativePath": "Dune.mkv"}}]})
    radarr4k = Fake("Radarr 4K", {"/movie": [{"id": 2, "path": "/movies4k/Dune (2021) 4K",
                                             "movieFile": {"path": "/movies4k/Dune (2021) 4K/Dune.mkv"}}]})
    sonarr4k = Fake("Sonarr 4K", {"/series": [{"id": 3, "path": "/tv4k/Show"}],
                                  "/episodefile?seriesId=3": [{"path": "/tv4k/Show/Season 1/S01E01.mkv"}]})
    monkeypatch.setattr(scanner_module, "connected",
                        lambda cfg: {"radarr": radarr, "radarr4k": radarr4k, "sonarr4k": sonarr4k})
    tracked = scanner_module.Scanner.tracked_files(scanner, {"show"})
    assert scanner_module.tracked_by(tracked, "/m/Dune (2021) 4K/Dune.mkv") == "Radarr 4K"
    assert scanner_module.tracked_by(tracked, "/m/Dune (2021)/Dune.mkv") == "Radarr"
    assert scanner_module.tracked_by(tracked, "/t/Show/Season 1/S01E01.mkv") == "Sonarr 4K"

    scanner.rescan(["/m/Dune (2021) 4K/Dune.mkv"])
    assert radarr4k.posted == [{"name": "RescanMovie", "movieId": 2}] and radarr.posted == []


def test_wide_films_get_the_resolution_of_their_width():
    from core.scanner import resolution, score
    assert resolution(3840, 1608) == 2160  # 2.39:1 4K
    assert resolution(3840, 2160) == 2160
    assert resolution(1920, 800) == 1080
    assert resolution(1280, 536) == 720
    assert resolution(2560, 1440) == 1080
    assert resolution(640, 480) == 480
    wide_4k = {"width": 3840, "height": 1608, "hdr": "HDR10", "size": 1}
    tall_4k = {"width": 3840, "height": 2160, "hdr": "", "size": 2}
    assert score(wide_4k) > score(tall_4k)  # both 4K, so HDR decides
    assert score(wide_4k) > score({"width": 1920, "height": 1080, "hdr": "DV", "size": 3})
