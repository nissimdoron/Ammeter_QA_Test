from socket import socket, AF_INET, SOCK_STREAM


def request_current_from_ammeter(port: int, command: bytes, timeout: float = 5.0) -> float:
    """Request a current measurement from an ammeter emulator and return it in Amperes."""
    with socket(AF_INET, SOCK_STREAM) as s:
        s.settimeout(timeout)
        s.connect(('localhost', port))
        s.sendall(command)
        data = s.recv(1024)
        if not data:
            raise ConnectionError(f"No data received from port {port} - check the command matches the ammeter.")
        current = float(data.decode('utf-8'))
        print(f"Received current measurement from port {port}: {current} A")
        return current
