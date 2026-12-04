"""Runtime smoke with outbound sockets and DNS denied in-process."""
import socket

from aethercosmos.experiments import run_experiment


def deny(*args,**kwargs):
    raise AssertionError("network access forbidden during offline runtime smoke")


def main():
    socket.socket.connect=deny
    socket.create_connection=deny
    socket.getaddrinfo=deny
    for name in ("circular-orbit","binary-star","planet-positions","sun-horizon"):
        run=run_experiment(name,{"steps":32} if name in {"circular-orbit","binary-star"} else {"samples":3})
        if run.status!="completed":
            raise RuntimeError(f"{name}: {run.status}")
        print(name,run.content_hash)


if __name__=="__main__":
    main()
