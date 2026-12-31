# Changelog

## 0.3.1

- **Wide films show the right resolution.** A film wider than 16:9 is shorter than its class, so a 2.39:1 4K film
  (3840x1608) was shown as 1080p and a 1920x800 one as 720p. The width now counts as well. Copies of the same class
  are then ranked by HDR, audio and size, so a 4K HDR copy isn't passed over for a slightly taller 4K one without HDR.

## 0.3.0

- **A copy is only removed if it's the file the scan saw.** Removing works from the last scan's list. If Radarr or
  Sonarr had upgraded a file at the same path since then, the new file could be the one moved. Its size and time are
  now checked first, and a file that's changed is left alone with a note to scan again.
- **Episodes Sonarr tracks are matched by their series.** A file was matched to Radarr or Sonarr by just its folder
  and name, so `Season 1/S01E01.mkv` looked the same in every show and the wrong copy could count as the tracked one.
  The film's or series' own folder is now part of the match.
- **A second Radarr and Sonarr, such as 4K ones.** New Radarr 4K and Sonarr 4K tabs in Settings. Copies they track are
  kept like Radarr's and Sonarr's, so a 4K copy is no longer ticked for removal and then downloaded again, and they're
  asked to rescan after a removal.
- **Identical files of any type.** A new setting, off by default, finds exact copies of any file (downloads, ISOs,
  backups, photos) in your libraries and any other folders you add, such as the whole array mapped to `/array`. Only
  files that share a size are read, whole-file checks are cached, and `appdata`, `system`, `domains`, hidden folders
  and files under 1 MB are skipped. Nothing is ticked: you choose what to remove.
- **Episodes named in words are episodes.** `Show Season 05 Episode 01.mkv` (or `Series 5 Ep 1`), and `Episode 01.mkv`
  in a season folder like `S05` or `Season 5`, weren't recognised, so a season's episodes were grouped as one film
  named after the folder. They're now read as episodes, and any other video under a season folder is treated as an
  extra rather than a film.
- **Two files Radarr or Sonarr track aren't duplicates.** They keep one file per film or episode, so two tracked files
  under one episode number (specials that share a slot, say) are left alone.
- **Pictures named after their folder are artwork.** `'Allo 'Allo!/'Allo 'Allo!.jpg` beside `poster.jpg` and
  `folder.jpg`, or `Dune (2021).jpg` beside `Dune (2021).mkv`, is there on purpose and no longer listed.
- **Identical extras are checked all the way through** before one is ticked, not just their size, start and end.
- **Keys and passwords are kept out of the logs.** Any API key or password, and any `apikey=`, `token=` or `password=` in a web address quoted by an error, is replaced by `***` before it's written. Log files, and the file that holds the login, can now only be read by the account the app runs as.
- **The dashboard shows 50 groups at a time**, with a Show more button. A big library could list tens of thousands
  and freeze the browser.
- **Far fewer pictures listed.** Copies that all have names players look for (`poster.jpg`, `folder.jpg`,
  `Film-poster.jpg`, `fanart.jpg` and so on) are there on purpose and are no longer listed. A copy under any other
  name, like `poster (1).jpg`, still is.
- **Openings, endings and specials aren't films.** Videos in a series' folder without an episode number (`OP.mkv`,
  `ED.mkv`, `Special 01.mkv`) were grouped as one film. They're now treated as extras: only identical copies are listed.

## 0.2.1

- **Much faster artwork check.** It could take hours on a big library. Episode thumbnails are now skipped (each is a
  different episode), a picture is only read when another in its folder has the same shape, JPEGs are read at a
  fraction of their size, a few are read at a time, and results are saved in batches.
- Extras are only read when two in the same folder are exactly the same size.
- Every step of a scan shows its own progress, and **Stop** works in all of them.
- The log says when a scan starts, how long each step took, and when it finishes or is stopped.

## 0.2.0

- **Scan now** finds films and episodes stored more than once, by TMDB, IMDb or TVDB ID (folder names and .nfo
  files) or title and year, across all your libraries.
- Each copy is read with ffprobe and frames are compared, so mislabelled files, different editions and different cuts
  aren't ticked for removal.
- The best copy is suggested to keep, or the one Radarr or Sonarr tracks.
- Also finds identical extras and the same picture saved twice.
- Ticked copies move to a recycle folder with their subtitles and artwork, and can be restored from History.
  They're emptied after 7 days (Settings).
- Scans run once a day by themselves, and at low priority.
- Jellyfin 10.11 no longer turns down the API key.

## 0.1.0

- First release: web UI with login, Dashboard, Logs, Settings and Contact pages.
- Connections to each app, with **Test connection**.
- Health check in the web UI, at `/health`, and as a Docker health check.
- The Dashboard lists the checks coming in the next releases.
