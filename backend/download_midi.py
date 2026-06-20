import os
import urllib.request

MIDI_URLS = [
    "https://raw.githubusercontent.com/skuldur/Classical-Piano-Composer/master/midi_songs/0f_murc.mid",
    "https://raw.githubusercontent.com/skuldur/Classical-Piano-Composer/master/midi_songs/8.mid",
    "https://raw.githubusercontent.com/skuldur/Classical-Piano-Composer/master/midi_songs/ahead_on_our_way_detail.mid",
    "https://raw.githubusercontent.com/skuldur/Classical-Piano-Composer/master/midi_songs/balamb.mid",
    "https://raw.githubusercontent.com/skuldur/Classical-Piano-Composer/master/midi_songs/barret.mid",
    "https://raw.githubusercontent.com/skuldur/Classical-Piano-Composer/master/midi_songs/BlueStone_Style.mid",
    "https://raw.githubusercontent.com/skuldur/Classical-Piano-Composer/master/midi_songs/Canyon.mid",
    "https://raw.githubusercontent.com/skuldur/Classical-Piano-Composer/master/midi_songs/castle.mid",
    "https://raw.githubusercontent.com/skuldur/Classical-Piano-Composer/master/midi_songs/chocobo.mid",
    "https://raw.githubusercontent.com/skuldur/Classical-Piano-Composer/master/midi_songs/clifff7.mid",
    "https://raw.githubusercontent.com/skuldur/Classical-Piano-Composer/master/midi_songs/cobblestone.mid",
    "https://raw.githubusercontent.com/skuldur/Classical-Piano-Composer/master/midi_songs/cosmo.mid",
    "https://raw.githubusercontent.com/skuldur/Classical-Piano-Composer/master/midi_songs/decisive.mid",
    "https://raw.githubusercontent.com/skuldur/Classical-Piano-Composer/master/midi_songs/dont_be_afraid.mid",
    "https://raw.githubusercontent.com/skuldur/Classical-Piano-Composer/master/midi_songs/Doom.mid",
    "https://raw.githubusercontent.com/skuldur/Classical-Piano-Composer/master/midi_songs/eyes_on_me.mid",
    "https://raw.githubusercontent.com/skuldur/Classical-Piano-Composer/master/midi_songs/ff3-toura.mid",
    "https://raw.githubusercontent.com/skuldur/Classical-Piano-Composer/master/midi_songs/ff4-airship.mid",
    "https://raw.githubusercontent.com/skuldur/Classical-Piano-Composer/master/midi_songs/ff4-death.mid",
    "https://raw.githubusercontent.com/skuldur/Classical-Piano-Composer/master/midi_songs/ff4-fight1.mid",
]

def download_midi_files(dest_dir):
    os.makedirs(dest_dir, exist_ok=True)
    print(f"Downloading sample MIDI files to {dest_dir}...")
    for url in MIDI_URLS:
        filename = url.split('/')[-1]
        filepath = os.path.join(dest_dir, filename)
        if os.path.exists(filepath):
            print(f"Skipping {filename} (already exists)")
            continue
        try:
            print(f"Downloading {filename}...")
            # Set User-Agent to avoid issues
            req = urllib.request.Request(
                url, 
                headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
            )
            with urllib.request.urlopen(req) as response, open(filepath, 'wb') as out_file:
                out_file.write(response.read())
        except Exception as e:
            print(f"Failed to download {filename}: {e}")
    print("Download complete!")

if __name__ == "__main__":
    dest = os.path.join(os.path.dirname(__file__), "data", "midi")
    download_midi_files(dest)
