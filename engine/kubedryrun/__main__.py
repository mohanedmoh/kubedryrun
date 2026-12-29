import signal
import sys

from .cli import main

signal.signal(signal.SIGTERM, signal.default_int_handler)  # "docker stop" ends everything as neatly as Ctrl+C
sys.exit(main(sys.argv[1:]))
