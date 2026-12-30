"""Noninteractive exports from the v2 task API."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from click.testing import CliRunner
from requests import HTTPError

from tm2 import cli


class ExportTest(unittest.TestCase):
    def setUp(self):
        self.runner = CliRunner()
        self.args = ['-a', 'http://localhost/', 'export']

    @patch('tmclilib.requests.get')
    def test_stdout_includes_closed_tasks(self, get):
        tasks = [{'id': 1, 'name': 'Café\n☕', 'closed': None},
                 {'id': 2, 'name': 'Done', 'closed': '2021-08-16'}]
        get.return_value.json.return_value = tasks
        result = self.runner.invoke(cli, self.args)
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertEqual(json.loads(result.output), tasks)
        get.assert_called_once_with('http://localhost/tasks/', {'mode': 'all'})

    @patch('tmclilib.requests.get')
    def test_empty_file_export(self, get):
        get.return_value.json.return_value = []
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'output.json'
            result = self.runner.invoke(cli, self.args + ['-f', str(path)])
            self.assertEqual(result.exit_code, 0, result.output)
            self.assertEqual(result.output, '')
            self.assertEqual(json.loads(path.read_bytes()), [])

    @patch('tmclilib.requests.get')
    def test_failed_request_preserves_previous_export(self, get):
        get.return_value.raise_for_status.side_effect = HTTPError('Unavailable')
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'tasks.json'
            path.write_bytes(b'[{"id": 7}]')
            result = self.runner.invoke(cli, self.args + ['--file', str(path)])
            self.assertNotEqual(result.exit_code, 0)
            self.assertIn('Unavailable', result.output)
            self.assertEqual(path.read_bytes(), b'[{"id": 7}]')
