import subprocess, re
text = 'Hello world! 100% $50 - a bargain + tax.'
text = re.sub(r'[^a-zA-Z0-9\s\%\$\-\+\.\,\?\'\"]', ' ', text)
text = re.sub(r'\s+', ' ', text).strip()
print('Text:', text)
try:
    subprocess.run(['edge-tts', '--text', text, '--voice', 'en-US-JennyNeural', '--write-media', 'test_subprocess.wav'], capture_output=True, text=True, check=True)
    print('Success')
except Exception as e:
    print('Error:', e)
