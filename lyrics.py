import time
import re
import serial
import syncedlyrics

# CHANGE 'COM9' to your Arduino's COM port!
arduino = serial.Serial('COM9', 9600, timeout=1)
time.sleep(2)

song_query = input("Enter Song & Artist (e.g., Blinding Lights The Weeknd): ")
print("Searching for synced lyrics...")

lrc_text = syncedlyrics.search(song_query)

if not lrc_text:
    print("No synced lyrics found for that song!")
    exit()

# Parse timestamps from the downloaded .lrc text
lyrics = []
pattern = re.compile(r'\[(\d+):(\d+\.\d+)\](.*)')
for line in lrc_text.splitlines():
    match = pattern.match(line.strip())
    if match:
        mins = int(match.group(1))
        secs = float(match.group(2))
        text = match.group(3).strip()
        if text:
            lyrics.append((mins * 60 + secs, text))

lyrics.sort(key=lambda x: x[0])

def format_for_lcd(text):
    # Cleanly split at a space so words don't break mid-letter across rows
    if len(text) <= 16:
        return text
    split_idx = text.rfind(' ', 0, 17)
    if split_idx == -1:
        split_idx = 16
    line1 = text[:split_idx].ljust(16)
    line2 = text[split_idx:].strip()[:16]
    return line1 + line2

input("Press ENTER right when you hit Play on the song!")
start_time = time.time()

for timestamp, line in lyrics:
    while (time.time() - start_time) < timestamp:
        time.sleep(0.05)
    print(f"[{timestamp:.2f}s] {line}")
    arduino.write((format_for_lcd(line) + '\n').encode('utf-8'))

print("Song finished!")
