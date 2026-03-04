import sys
import types


def _install_boto3_stub():
    if "boto3" in sys.modules:
        return
    mod = types.ModuleType("boto3")

    def client(*args, **kwargs):
        return object()

    mod.client = client
    sys.modules["boto3"] = mod


def _install_httpx_stub():
    if "httpx" in sys.modules:
        return
    mod = types.ModuleType("httpx")

    class Client:
        def __init__(self, *args, **kwargs):
            pass

        def get(self, *args, **kwargs):
            raise NotImplementedError

        def post(self, *args, **kwargs):
            raise NotImplementedError

        def close(self):
            pass

    class TimeoutException(Exception):
        pass

    class NetworkError(Exception):
        pass

    class HTTPStatusError(Exception):
        pass

    mod.Client = Client
    mod.TimeoutException = TimeoutException
    mod.NetworkError = NetworkError
    mod.HTTPStatusError = HTTPStatusError
    sys.modules["httpx"] = mod


def _install_psycopg_stub():
    if "psycopg" in sys.modules:
        return
    mod = types.ModuleType("psycopg")

    def connect(*args, **kwargs):
        raise NotImplementedError

    mod.connect = connect
    sys.modules["psycopg"] = mod


def _install_dotenv_stub():
    if "dotenv" in sys.modules:
        return
    mod = types.ModuleType("dotenv")

    def load_dotenv(*args, **kwargs):
        return False

    mod.load_dotenv = load_dotenv
    sys.modules["dotenv"] = mod


_install_boto3_stub()
_install_httpx_stub()
_install_psycopg_stub()
_install_dotenv_stub()
