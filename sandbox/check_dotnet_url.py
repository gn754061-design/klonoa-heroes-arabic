import urllib.request
url = 'https://builds.dotnet.microsoft.com/dotnet/Sdk/10.0.404/dotnet-sdk-10.0.404-linux-x64.tar.gz'
try:
    r = urllib.request.urlopen(url, timeout=20)
    print('status', r.status, 'length', r.headers.get('Content-Length'))
except Exception as e:
    print('ERROR', e)
