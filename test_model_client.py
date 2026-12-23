"""Provider configuration tests. No network: env parsing and stubs only."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agent import Agent
from import_notes import parse_file
from model_client import ModelClient


def client(env):
    with patch.dict(os.environ, env, clear=True):
        return ModelClient()


class ProviderConfig(unittest.TestCase):
    def test_offline_default_and_legacy_local(self):
        self.assertEqual(client({}).provider, 'offline')
        legacy = client({'BOARD_CHAT': 'm'})
        self.assertEqual((legacy.provider, legacy.url),
                         ('local', 'http://127.0.0.1:11434/v1/'))
        self.assertFalse(ModelClient(False).chat)

    def test_deepseek_cloud_preset(self):
        c = client({'BOARD_PROVIDER': 'deepseek', 'DEEPSEEK_API_KEY': 'sk-secret-value'})
        self.assertEqual(c.url, 'https://api.deepseek.com/v1/')
        self.assertEqual(c.chat, 'deepseek-chat')
        self.assertTrue(c.is_cloud)
        self.assertNotIn('sk-secret-value', json.dumps(c.describe()))
        with self.assertRaises(ValueError):
            client({'BOARD_PROVIDER': 'deepseek'})

    def test_deepseek_local_defaults_tool_off(self):
        c = client({'BOARD_PROVIDER': 'deepseek-local'})
        self.assertEqual(c.chat, 'deepseek-r1:7b')
        self.assertEqual(c.tool_mode, 'off')
        self.assertFalse(c.is_cloud)

    def test_cloud_requires_https_and_key(self):
        with self.assertRaises(ValueError):
            client({'BOARD_PROVIDER': 'cloud',
                    'BOARD_BASE_URL': 'http://example.com/v1',
                    'BOARD_API_KEY': 'k', 'BOARD_CHAT': 'm'})
        with self.assertRaises(ValueError):
            client({'BOARD_PROVIDER': 'cloud',
                    'BOARD_BASE_URL': 'https://example.com/v1',
                    'BOARD_CHAT': 'm'})
        c = client({'BOARD_PROVIDER': 'cloud',
                    'BOARD_BASE_URL': 'https://example.com/v1/',
                    'BOARD_API_KEY': 'k', 'BOARD_CHAT': 'm'})
        self.assertEqual(c.url, 'https://example.com/v1/')

    def test_unknown_provider_rejected(self):
        with self.assertRaises(ValueError):
            client({'BOARD_PROVIDER': 'whatever'})


class DraftOnlyModel(ModelClient):
    """Local DeepSeek stand-in: no tool calls, drafts from facts."""

    def __init__(self):
        super().__init__(False)
        self.provider = 'deepseek-local'
        self.chat = 'deepseek-r1:7b'
        self.tool_mode = 'off'
        self.calls = []

    def post(self, path, payload):
        self.calls.append(payload)
        assert 'tools' not in payload
        return {'choices': [{'message': {
            'content': '固定宽度 1000 mm，长度为 2100 或 2500 mm。'
                       '宽度不支持非标定制。[C01]'}}]}


class ToolModeOff(unittest.TestCase):
    def test_rules_pick_tool_model_drafts(self):
        with tempfile.TemporaryDirectory() as tmp:
            model = DraftOnlyModel()
            agent = Agent(model, Path(tmp) / 'vectors.db')
            r = agent.run('A型饰面板多宽')
            self.assertEqual(r['route'], '规则')
            self.assertEqual(r['attempts'], 1)
            self.assertIn('[C01]', r['draft'])


class ImportFormats(unittest.TestCase):
    def test_csv_and_json_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / 'rows.csv'
            csv_path.write_text(
                'id,product,title,loc,quote,answer,topics,review\n'
                'C99,C,标题,§ C99,原文,答复,size|thick,false\n',
                encoding='utf-8')
            rows = parse_file(csv_path)
            self.assertEqual(rows[0]['topics'], ['size', 'thick'])
            self.assertFalse(rows[0]['review'])
            json_path = Path(tmp) / 'rows.json'
            json_path.write_text(json.dumps([dict(
                id='S99', product='S', title='t', loc='l', quote='q',
                answer='a', topics=['size'], review=True)]),
                encoding='utf-8')
            self.assertTrue(parse_file(json_path)[0]['review'])


if __name__ == '__main__':
    unittest.main()
