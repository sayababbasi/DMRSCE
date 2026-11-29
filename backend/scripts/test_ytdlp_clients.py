import yt_dlp

clients = ['android', 'ios', 'mweb', 'tv', 'tvhtml5smart', 'web']

for client in clients:
    ydl_opts = {
        'extractor_args': {'youtube': {'player_client': [client]}},
        'quiet': True,
        'no_warnings': True
    }
    print(f"\n--- Testing client: {client} ---")
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info('https://youtu.be/shNg5QDT2ts', download=False)
            print("SUCCESS! Title:", info.get('title'))
    except Exception as e:
        print("FAILED:", str(e).split('\n')[0])
