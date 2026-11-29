from pytubefix import YouTube

try:
    yt = YouTube('https://youtu.be/shNg5QDT2ts', 'WEB')
    print("WEB Client Title:", yt.title)
except Exception as e:
    print("WEB Client Failed:", str(e))

try:
    yt = YouTube('https://youtu.be/shNg5QDT2ts', 'ANDROID')
    print("ANDROID Client Title:", yt.title)
except Exception as e:
    print("ANDROID Client Failed:", str(e))
