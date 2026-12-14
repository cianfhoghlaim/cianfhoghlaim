// BAML Schema: Unsloth Studio Gemma 4 Vision Music Screenshot Track Extractor

class ExtractedMusicTrack {
  artist string
  title string
  album string?
  duration_text string?
  playlist_name string?
  confidence float
}

class MusicScreenshotExtraction {
  source_app string @description("spotify | apple_music | bandcamp | soundcloud | navidrome | unknown")
  tracks ExtractedMusicTrack[]
}

function ExtractPlaylistFromScreenshot(
  screenshot: image
) -> MusicScreenshotExtraction {
  client MediaIntelPrimary
  prompt #"
    {{ _.role("user") }}
    Extract every visible song/track row (artist, title, optional album & duration)
    from this music player screenshot so downstream ISRC & MusicBrainz resolution
    can migrate it to the sovereign Navidrome + Beets library.

    {{ ctx.output_format }}

    screenshot: {{ screenshot }}
  "#
}
