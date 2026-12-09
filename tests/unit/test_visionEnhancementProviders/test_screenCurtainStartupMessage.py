# A part of NonVisual Desktop Access (NVDA)
# Copyright (C) 2026 NV Access Limited
# This file may be used under the terms of the GNU General Public License, version 2 or later, as modified by the NVDA license.
# For full terms and any additional permissions, see the NVDA license file: https://github.com/nvaccess/nvda/blob/master/copying.txt

"""Unit tests for the Screen Curtain message spoken at startup when no sound announces it."""

import unittest
from unittest import mock

import ui
from screenCurtain import _screenCurtain
from screenCurtain._screenCurtain import ENABLED_MESSAGE, ScreenCurtain


def _makeCurtain(*, playToggleSounds: bool, initialised: bool, enableFails: bool = False):
	"""Run ScreenCurtain._applyConfig on a bare instance with the given settings.

	:return: The instance, and the mock standing in for the postNvdaStartup extension point.
	"""
	curtain = ScreenCurtain.__new__(ScreenCurtain)
	curtain._enabled = False
	settings = {"enabled": True, "playToggleSounds": playToggleSounds}
	postStartup = mock.Mock()
	enable = mock.Mock(side_effect=RuntimeError("boom") if enableFails else None)
	with (
		mock.patch.object(_screenCurtain.config, "conf", {"screenCurtain": settings}),
		mock.patch.object(_screenCurtain, "postNvdaStartup", postStartup),
		mock.patch.object(
			_screenCurtain._TrackNVDAInitialization,
			"isInitializationComplete",
			return_value=initialised,
		),
		mock.patch.object(ScreenCurtain, "enable", enable),
		mock.patch.object(ScreenCurtain, "_postInitialisationActivationFailureMessage"),
	):
		curtain._applyConfig()
	return curtain, postStartup


class TestStartupMessage(unittest.TestCase):
	def test_silentStartupIsAnnouncedAfterNvdaStarts(self):
		curtain, postStartup = _makeCurtain(playToggleSounds=False, initialised=False)
		postStartup.register.assert_called_once_with(curtain._postInitialisationActivationMessage)

	def test_soundStartupIsNotAnnouncedByVoice(self):
		_, postStartup = _makeCurtain(playToggleSounds=True, initialised=False)
		postStartup.register.assert_not_called()

	def test_enablingAfterStartupIsLeftToTheCommand(self):
		_, postStartup = _makeCurtain(playToggleSounds=False, initialised=True)
		postStartup.register.assert_not_called()

	def test_failureIsNotAnnouncedAsSuccess(self):
		curtain, postStartup = _makeCurtain(playToggleSounds=False, initialised=False, enableFails=True)
		self.assertNotIn(
			mock.call(curtain._postInitialisationActivationMessage),
			postStartup.register.call_args_list,
		)

	def test_messageIsSpokenOnceAndUnregistered(self):
		curtain = ScreenCurtain.__new__(ScreenCurtain)
		curtain._enabled = False
		postStartup = mock.Mock()
		with (
			mock.patch.object(_screenCurtain, "postNvdaStartup", postStartup),
			mock.patch.object(ui, "message") as message,
		):
			curtain._postInitialisationActivationMessage()
		message.assert_called_once_with(ENABLED_MESSAGE)
		postStartup.unregister.assert_called_once_with(curtain._postInitialisationActivationMessage)
