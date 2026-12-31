import pytest

from starling.app import Starling


@pytest.fixture(autouse=True)
def any_screen(monkeypatch):
    """Let test windows be larger than a small screen, where Windows would shrink them."""
    resize = Starling.SetClientSize

    def set_client_size(self, *size):
        self.SetMaxSize((9000, 9000))
        resize(self, *size)

    monkeypatch.setattr(Starling, "SetClientSize", set_client_size)
