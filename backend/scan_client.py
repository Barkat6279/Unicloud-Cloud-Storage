"""ClamD INSTREAM client. The scanner must be on a private trusted network."""
import argparse, socket, struct, sys

def scan(path, host='127.0.0.1', port=3310):
    with socket.create_connection((host, port), timeout=20) as connection:
        connection.settimeout(20)
        connection.sendall(b'zINSTREAM\x00')
        with open(path, 'rb') as source:
            while True:
                chunk = source.read(64 * 1024)
                if not chunk:
                    break
                connection.sendall(struct.pack('!I', len(chunk)) + chunk)
        connection.sendall(b'\x00\x00\x00\x00')
        response = b''
        while b'\x00' not in response and len(response) < 8192:
            chunk = connection.recv(1024)
            if not chunk:
                break
            response += chunk
        if response.rstrip(b'\x00\r\n').endswith(b': OK'):
            return 0
        if b' FOUND' in response:
            return 1
        return 2

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, default=3310)
    parser.add_argument('file')
    args = parser.parse_args()
    try:
        result = scan(args.file, args.host, args.port)
    except OSError:
        result = 2
    raise SystemExit(result)
if __name__ == '__main__':
    main()
