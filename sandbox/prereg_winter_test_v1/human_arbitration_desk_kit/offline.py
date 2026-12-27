"""Offline guard for the desk and isolated regression processes."""
import sys

events = []


def deny(event, *args, **kwargs):
    events.append(str(event))
    raise RuntimeError('offline: ' + str(event))


def guard(event, args):
    if event.startswith(('socket.', 'urllib.', 'http.client.')):
        deny(event)


sys.addaudithook(guard)
import urllib.request
import http.client
import socket

urllib.request.urlopen = urllib.request.OpenerDirector.open = deny
http.client.HTTPConnection.request = http.client.HTTPConnection.connect = deny
http.client.HTTPSConnection.connect = socket.create_connection = deny

if __name__ == '__main__':
    import runpy
    from pathlib import Path
    sys.path.insert(0, str(Path.cwd()))
    sys.argv.pop(0)
    try:
        runpy.run_path(sys.argv[0], run_name='__main__')
    finally:
        print('offline socket_events=', len(events), 'api_calls=0 ¥0.00')
        if events:
            raise SystemExit(1)
