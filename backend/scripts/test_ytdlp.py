import yt_dlp
ydl_opts = {'extractor_args': {'youtube': {'player_client': ['android']}}}
with yt_dlp.YoutubeDL(ydl_opts) as ydl:
    info = ydl.extract_info('https://youtu.be/shNg5QDT2ts', download=False)
    print(info['title'])
