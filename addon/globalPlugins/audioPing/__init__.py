# AudioPing NVDA add-on
# Copyright (C) 2026
# This file is covered by the GNU General Public License.

from __future__ import annotations

import math
import struct
import threading
from typing import Any, ClassVar

import config
import globalPluginHandler
import gui
import nvwave
import wx
from logHandler import log

from gui import guiHelper

ADDON_SECTION = "audioPing"

SIGNAL_LEVELS: dict[str, tuple[str, float]] = {
	"veryQuiet": (_("Very quiet"), 0.0015),
	"quiet": (_("Quiet"), 0.004),
}

INTERVALS: dict[str, tuple[str, float]] = {
	"250": (_("250 ms"), 0.25),
	"500": (_("500 ms"), 0.5),
	"1000": (_("1 second"), 1.0),
}

DEFAULT_LEVEL = "veryQuiet"
DEFAULT_INTERVAL = "500"
SAMPLE_RATE = 44100
BITS_PER_SAMPLE = 16
CHANNELS = 1
TONE_FREQUENCY = 40.0
PING_DURATION = 0.08


def _ensureConfigSpec() -> None:
	"""Register AudioPing settings with NVDA's standard configuration system."""
	config.conf.spec[ADDON_SECTION] = {
		"enabled": "boolean(default=True)",
		"level": f"string(default={DEFAULT_LEVEL})",
		"interval": f"string(default={DEFAULT_INTERVAL})",
	}


def _getConfigValue(key: str, default: str | bool) -> str | bool:
	try:
		section = config.conf[ADDON_SECTION]
		value = section[key]
	except Exception:
		return default
	return value if isinstance(value, type(default)) else default


def isEnabled() -> bool:
	return bool(_getConfigValue("enabled", True))


def getLevel() -> str:
	value = str(_getConfigValue("level", DEFAULT_LEVEL))
	return value if value in SIGNAL_LEVELS else DEFAULT_LEVEL


def getInterval() -> str:
	value = str(_getConfigValue("interval", DEFAULT_INTERVAL))
	return value if value in INTERVALS else DEFAULT_INTERVAL


def _makePing(amplitude: float) -> bytes:
	"""Build one short low-amplitude PCM buffer.

	The signal is intentionally a very low frequency sine wave with a short fade in/out.
	That keeps the output stream active while making clicks and audible tones unlikely.
	"""
	sampleCount = max(1, int(SAMPLE_RATE * PING_DURATION))
	frames = bytearray()
	maxValue = 32767 * amplitude
	fadeSamples = max(1, int(sampleCount * 0.15))
	for index in range(sampleCount):
		phase = 2.0 * math.pi * TONE_FREQUENCY * index / SAMPLE_RATE
		fade = 1.0
		if index < fadeSamples:
			fade = index / fadeSamples
		elif index > sampleCount - fadeSamples:
			fade = (sampleCount - index) / fadeSamples
		value = int(maxValue * fade * math.sin(phase))
		frames.extend(struct.pack("<h", value))
	return bytes(frames)


class AudioPingService:
	"""Owns the background audio stream and stops it cooperatively."""

	def __init__(self) -> None:
		self._stopEvent = threading.Event()
		self._thread: threading.Thread | None = None
		self._lock = threading.RLock()

	def start(self) -> None:
		with self._lock:
			if self._thread and self._thread.is_alive():
				return
			if not isEnabled():
				return
			self._stopEvent.clear()
			self._thread = threading.Thread(target=self._run, name="AudioPing", daemon=True)
			self._thread.start()

	def stop(self) -> None:
		with self._lock:
			thread = self._thread
			self._stopEvent.set()
		if thread and thread.is_alive():
			thread.join(timeout=2.0)
		with self._lock:
			if self._thread is thread:
				self._thread = None

	def restart(self) -> None:
		self.stop()
		self.start()

	def _run(self) -> None:
		player = None
		try:
			player = nvwave.WavePlayer(CHANNELS, SAMPLE_RATE, BITS_PER_SAMPLE)
			while not self._stopEvent.is_set():
				levelKey = getLevel()
				intervalKey = getInterval()
				ping = _makePing(SIGNAL_LEVELS[levelKey][1])
				try:
					player.feed(ping)
				except Exception:
					log.exception("AudioPing failed to feed audio data")
					break
				self._stopEvent.wait(INTERVALS[intervalKey][1])
		except Exception:
			log.exception("AudioPing failed to open or maintain the audio output")
		finally:
			if player is not None:
				try:
					player.stop()
					player.close()
				except Exception:
					log.debugWarning("AudioPing failed to close the audio output cleanly", exc_info=True)


_service = AudioPingService()


class AudioPingSettingsPanel(gui.settingsDialogs.SettingsPanel):
	title = _("AudioPing")

	_levelKeys: ClassVar[list[str]] = list(SIGNAL_LEVELS.keys())
	_intervalKeys: ClassVar[list[str]] = list(INTERVALS.keys())

	def makeSettings(self, settingsSizer: wx.Sizer) -> None:
		sizerHelper = guiHelper.BoxSizerHelper(self, sizer=settingsSizer)
		self.enabledCheckBox = sizerHelper.addItem(wx.CheckBox(self, label=_("&Enable AudioPing")))
		self.levelChoice = sizerHelper.addLabeledControl(
			_("Signal &level:"),
			wx.Choice,
			choices=[SIGNAL_LEVELS[key][0] for key in self._levelKeys],
		)
		self.intervalChoice = sizerHelper.addLabeledControl(
			_("&Ping interval:"),
			wx.Choice,
			choices=[INTERVALS[key][0] for key in self._intervalKeys],
		)
		self.enabledCheckBox.SetValue(isEnabled())
		self.levelChoice.SetSelection(self._levelKeys.index(getLevel()))
		self.intervalChoice.SetSelection(self._intervalKeys.index(getInterval()))

	def onSave(self) -> None:
		config.conf[ADDON_SECTION]["enabled"] = self.enabledCheckBox.IsChecked()
		config.conf[ADDON_SECTION]["level"] = self._levelKeys[self.levelChoice.GetSelection()]
		config.conf[ADDON_SECTION]["interval"] = self._intervalKeys[self.intervalChoice.GetSelection()]
		_service.restart()


class GlobalPlugin(globalPluginHandler.GlobalPlugin):
	def __init__(self, *args: Any, **kwargs: Any) -> None:
		super().__init__(*args, **kwargs)
		_ensureConfigSpec()
		gui.settingsDialogs.NVDASettingsDialog.categoryClasses.append(AudioPingSettingsPanel)
		_service.start()

	def terminate(self) -> None:
		_service.stop()
		try:
			gui.settingsDialogs.NVDASettingsDialog.categoryClasses.remove(AudioPingSettingsPanel)
		except ValueError:
			pass
		super().terminate()
