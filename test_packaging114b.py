import unittest
from unittest.mock import patch
import sys, types
import desktop
class Packaging(unittest.TestCase):
    def test_source_smoke(self):
        # Hardware libraries unavailable in Linux test environment; frozen CI must import real ones.
        with patch.dict(sys.modules,{n:types.ModuleType(n) for n in ('sounddevice','mido','rtmidi','tkinter')}),patch('native_bridge.status',return_value={'mode':'SDK'}):
            desktop.self_test()
    def test_reject_missing_sdk(self):
        with patch.dict(sys.modules,{n:types.ModuleType(n) for n in ('sounddevice','mido','rtmidi','tkinter')}),patch('native_bridge.status',return_value={'mode':'CORE_ONLY'}):
            with self.assertRaises(AssertionError): desktop.self_test()
