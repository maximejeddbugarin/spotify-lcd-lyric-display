import asyncio
import msvcrt
import re
import textwrap
import time
import serial
import syncedlyrics
from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as MediaManager

# ================= CONFIGURATION =================
COM_PORT = 'COM9'       # Change to your Arduino/ESP32 COM port
BAUD_RATE = 115200
COLS, ROWS = 20, 4      # Change to (16, 2) if using a 16x2 LCD
DEFAULT_OFFSET = 0.4    # Default timing offset in seconds
# =================================================

arduino = serial.Serial(COM_PORT, BAUD_RATE, timeout=0.05)
time.sleep(2)

def parse_lrc(lrc_text):
    """Parses .lrc timestamps and inserts ~MUSIC~ markers for instrumental gaps."""
    raw_lyrics = []
    pattern = re.compile(r'\[(\d+):(\d+\.\d+)\](.*)')

    for line in lrc_text.splitlines():
        match = pattern.match(line.strip())
        if match:
            mins, secs = int(match.group(1)), float(match.group(2))
            text = match.group(3).strip()
            if not text or text in ("♪", "♫", "...", "(Instrumental)"):
                text = "~MUSIC~"
            raw_lyrics.append((mins * 60 + secs, text))

    raw_lyrics.sort(key=lambda x: x[0])
    final_lyrics = []

    # Show music icon if there is an intro longer than 3 seconds
    if raw_lyrics and raw_lyrics[0][0] > 3.0 and raw_lyrics[0][1] != "~MUSIC~":
        final_lyrics.append((0.0, "~MUSIC~"))

    for i, (ts, text) in enumerate(raw_lyrics):
        final_lyrics.append((ts, text))
        # Show music icon during instrumental breaks longer than 6.5 seconds
        if i + 1 < len(raw_lyrics):
            next_ts = raw_lyrics[i + 1][0]
            if text != "~MUSIC~" and (next_ts - ts) > 6.5:
                final_lyrics.append((ts + 4.5, "~MUSIC~"))

    return final_lyrics

def format_for_lcd(text):
    """Wraps text cleanly at word boundaries and joins rows with '|' delimiter."""
    if text == "~MUSIC~":
        return "~MUSIC~"
    lines = textwrap.wrap(text, width=COLS, break_long_words=False)[:ROWS]
    return "|".join(lines)

async def get_media_info(manager):
    """Fetches current track title, artist, and interpolated playback position via WinRT."""
    session = manager.get_current_session()
    if not session:
        return None

    info = await session.try_get_media_properties_async()
    timeline = session.get_timeline_properties()
    playback = session.get_playback_info()

    pos = timeline.position.total_seconds()
    is_playing = (playback.playback_status == 4)  # 4 == Playing

    if is_playing and timeline.last_updated_time:
        elapsed = time.time() - timeline.last_updated_time.timestamp()
        if elapsed >= 0:
            pos += elapsed

    return {
        "title": info.title,
        "artist": info.artist,
        "position": pos,
    }

async def spotify_mode():
    """Automatically tracks Windows/Spotify playback and streams synced lyrics."""
    manager = await MediaManager.request_async()
    current_song_id, lyrics, last_sent_line = "", [], ""
    offset = DEFAULT_OFFSET

    print("\n[Spotify Auto-Sync Active] Press '+' or '-' to adjust timing | Ctrl+C for menu")
    arduino.write(b"Spotify Mode|Play a song!|Waiting...\n")

    while True:
        # Live timing offset adjustment via keyboard
        if msvcrt.kbhit():
            key = msvcrt.getch()
            if key in (b'+', b'='):
                offset += 0.2
                print(f"Timing offset: {offset:+.1f}s (earlier)")
            elif key in (b'-', b'_'):
                offset -= 0.2
                print(f"Timing offset: {offset:+.1f}s (later)")

        try:
            media = await get_media_info(manager)
            if not media or not media["title"]:
                await asyncio.sleep(0.2)
                continue

            song_id = f"{media['title']} - {media['artist']}"
            if song_id != current_song_id:
                current_song_id = song_id
                last_sent_line = ""
                print(f"\nNow Playing: {song_id}")
                arduino.write(f"Now Playing:|{media['title'][:COLS]}|{media['artist'][:COLS]}\n".encode('utf-8'))

                lrc_text = syncedlyrics.search(f"{media['title']} {media['artist']}")
                if lrc_text:
                    lyrics = parse_lrc(lrc_text)
                    print(f"Loaded {len(lyrics)} synced events!")
                else:
                    lyrics = []
                    arduino.write(f"{media['title'][:COLS]}|{media['artist'][:COLS]}|(No lyrics found)\n".encode('utf-8'))

            if lyrics:
                pos = media["position"] + offset
                active_line = ""
                for timestamp, text in lyrics:
                    if pos >= timestamp:
                        active_line = text
                    else:
                        break

                if active_line and active_line != last_sent_line:
                    last_sent_line = active_line
                    print(f"[{pos:.1f}s] {'♪ Music...' if active_line == '~MUSIC~' else active_line}")
                    arduino.write((format_for_lcd(active_line) + '\n').encode('utf-8'))

        except Exception:
            pass

        await asyncio.sleep(0.05)

def manual_mode():
    """Manual song search with Enter-to-start timer."""
    while True:
        arduino.write(b"Manual Mode|Type a song in|Command Prompt...\n")
        song_query = input("\nEnter Song & Artist (or type 'menu'): ")
        if song_query.lower() == 'menu':
            break

        print("Searching for synced lyrics...")
        lrc_text = syncedlyrics.search(song_query)
        if not lrc_text:
            print("No synced lyrics found!")
            continue

        lyrics = parse_lrc(lrc_text)
        input("Press ENTER right when you hit Play! (Ctrl+C to switch songs)")
        start_time = time.time()

        try:
            for timestamp, line in lyrics:
                while (time.time() - start_time) < timestamp:
                    time.sleep(0.02)
                print(f"[{timestamp:.2f}s] {'♪ Music...' if line == '~MUSIC~' else line}")
                arduino.write((format_for_lcd(line) + '\n').encode('utf-8'))
            print("\nSong finished!")
        except KeyboardInterrupt:
            print("\nStopped!")

def main():
    while True:
        print("\n=== ARDUINO LYRIC DISPLAY ===")
        print("1 - Spotify / Windows Auto-Sync")
        print("2 - Manual Song Search")
        print("3 - Quit")
        choice = input("Choose (1, 2, or 3): ").strip()

        if choice == '1':
            try:
                asyncio.run(spotify_mode())
            except KeyboardInterrupt:
                print("\nExited Spotify mode.")
        elif choice == '2':
            manual_mode()
        elif choice == '3':
            arduino.write(b"Goodbye!\n")
            break
        else:
            print("Please type 1, 2, or 3.")

if __name__ == "__main__":
    main()
