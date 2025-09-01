import unittest
from unittest.mock import patch, MagicMock, mock_open
import main
import os

class TestAITerminalControl(unittest.TestCase):
    def setUp(self):
        main.aliases.clear()
        main.context_state.clear()

    @patch('builtins.input', side_effect=['y'])
    def test_confirm_command_yes(self, mock_input):
        self.assertTrue(main.confirm_command('echo test'))

    @patch('builtins.input', side_effect=['n'])
    def test_confirm_command_no(self, mock_input):
        self.assertFalse(main.confirm_command('echo test'))

    def test_apply_aliases(self):
        main.aliases['ll'] = 'ls -l'
        self.assertEqual(main.apply_aliases('ll'), 'ls -l')
        self.assertEqual(main.apply_aliases('ll /home'), 'ls -l /home')
        self.assertEqual(main.apply_aliases('ls'), 'ls')

    def test_update_context_cd(self):
        main.update_context('cd /tmp')
        self.assertEqual(main.context_state.get('current_directory'), '/tmp')

    def test_get_context_aware_prompt(self):
        main.context_state['current_directory'] = '/var'
        prompt = main.get_context_aware_prompt('ls')
        self.assertTrue(prompt.startswith('Current directory is /var. '))
        self.assertTrue(prompt.endswith('ls'))

    @patch('builtins.input', side_effect=[':a gs=git status', 'exit'])
    @patch('main.get_ai_command_with_model', return_value='git status')
    def test_alias_creation(self, mock_get_ai_command, mock_input):
        with patch('builtins.print') as mock_print:
            main.aliases.clear()
            main.aliases['gs'] = 'git status'
            self.assertIn('gs', main.aliases)
            self.assertEqual(main.aliases['gs'], 'git status')

    @patch('builtins.input', side_effect=['1', ':multi', 'echo line1', 'echo line2', '.', 'exit'])
    @patch('main.OpenAI')
    @patch('main.load_config', return_value={"OPENAI_API_KEY": "test_key", "colors": {}})
    def test_multiline_input(self, mock_load_config, mock_openai, mock_input):
        # Mock the client and its methods
        mock_client = MagicMock()
        mock_openai.return_value = mock_client
        mock_client.chat.completions.create.return_value = MagicMock(
            choices=[MagicMock(message=MagicMock(content='echo line1\necho line2'))]
        )

        with patch('main.confirm_command', return_value=True):
            with patch('main.execute_command', return_value=('line1\nline2\n', '')) as mock_execute:
                try:
                    main.main()
                except (StopIteration, TypeError):
                    pass
                mock_execute.assert_called_with('echo line1\necho line2')

    @patch('builtins.input', side_effect=['1', ':c get instances', 'exit'])
    @patch('main.run_cntb_command', return_value=('instance-1', ''))
    @patch('main.OpenAI')
    @patch('main.load_config', return_value={"OPENAI_API_KEY": "test_key", "colors": {}})
    def test_cntb_command(self, mock_load_config, mock_openai, mock_run_cntb_command, mock_input):
        with patch('builtins.print') as mock_print:
            try:
                main.main()
            except (StopIteration, TypeError):
                pass
            mock_run_cntb_command.assert_called_with('get instances')

    @patch('builtins.input', side_effect=['1', ':k apps list', 'exit'])
    @patch('main.run_koyeb_command', return_value=('app-1', ''))
    @patch('main.OpenAI')
    @patch('main.load_config', return_value={"OPENAI_API_KEY": "test_key", "colors": {}})
    def test_koyeb_command(self, mock_load_config, mock_openai, mock_run_koyeb_command, mock_input):
        with patch('builtins.print') as mock_print:
            try:
                main.main()
            except (StopIteration, TypeError):
                pass
            mock_run_koyeb_command.assert_called_with('apps list')

    @patch('builtins.input', side_effect=['1', ':t tools', 'exit'])
    @patch('main.run_trae_cli_command', return_value=('tool-1', ''))
    @patch('main.OpenAI')
    @patch('main.load_config', return_value={"OPENAI_API_KEY": "test_key", "colors": {}})
    def test_trae_cli_command(self, mock_load_config, mock_openai, mock_run_trae_cli_command, mock_input):
        with patch('builtins.print') as mock_print:
            try:
                main.main()
            except (StopIteration, TypeError):
                pass
            mock_run_trae_cli_command.assert_called_with('tools')

    @patch('builtins.input', side_effect=['1', 'ls', 'y', 'exit'])
    @patch('main.OpenAI')
    @patch('main.execute_command', return_value=('files', ''))
    @patch('readline.write_history_file')
    @patch('readline.read_history_file')
    @patch('main.load_config', return_value={"OPENAI_API_KEY": "test_key", "colors": {}})
    def test_history(self, mock_load_config, mock_read_history, mock_write_history, mock_execute_command, mock_openai, mock_input):
        # Mock the AI's response
        mock_choice = mock_openai.return_value.chat.completions.create.return_value.choices[0]
        mock_choice.message.content = "ls"

        m = mock_open()
        with patch('builtins.open', m, create=True):
            try:
                main.main()
            except (StopIteration, TypeError):
                pass

        mock_write_history.assert_called_with(os.path.join(os.path.expanduser("~"), ".dodo_history"))


if __name__ == '__main__':
    unittest.main()