"""Separate token-role custody with synthetic tokens, no remote transport."""
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from factory_runner.git import ScopedGitTransport
from factory_runner.git_credential import credential


class ScopedCredentials(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
        self.file=self.root/'git-token';self.file.write_text('synthetic_git_role_'+'x'*40);self.file.chmod(0o600)
        self.config=SimpleNamespace(repository='test/fixture',credentials={'github_git':self.file},paths={'work':self.root/'work','checkout':self.root/'checkout'})
        self.env=ScopedGitTransport(self.config).env(True)
    def test_git_helper_is_fixed_to_https_repository_and_only_git_token(self):
        value=credential(['get'],b'protocol=https\nhost=github.com\npath=test/fixture.git\n\n',self.env)
        self.assertIn('password=synthetic_git_role_',value)
        self.assertEqual(self.env['GIT_CONFIG_VALUE_3'],'false');self.assertEqual(self.env['GIT_CONFIG_VALUE_2'],'true')
        self.assertEqual(self.env['FACTORY_GIT_TOKEN_FILE'],str(self.file));self.assertEqual(self.env['GIT_ALLOW_PROTOCOL'],'https')
        self.assertNotIn('GITHUB_TOKEN',self.env);self.assertNotIn('OPENAI_API_KEY',self.env)
    def test_other_hosts_repositories_protocols_and_duplicate_fields_are_refused(self):
        for query in [b'protocol=https\nhost=evil.example\npath=test/fixture.git\n',b'protocol=https\nhost=github.com\npath=other/repo.git\n',b'protocol=ssh\nhost=github.com\npath=test/fixture.git\n',b'protocol=https\nhost=github.com\nhost=github.com\npath=test/fixture.git\n']:
            with self.assertRaises(ValueError):credential(['get'],query,self.env)
        self.assertEqual(credential(['store'],b'',self.env),'')
    def test_modern_git_repeated_metadata_does_not_change_destination_authority(self):
        query=b'capability[]=authtype\ncapability[]=state\nprotocol=https\nhost=github.com\npath=test/fixture.git\nwwwauth[]=Basic realm="GitHub"\n\n'
        self.assertIn('username=x-access-token',credential(['get'],query,self.env))
        for changed in (query.replace(b'test/fixture.git',b'other/repo.git'),
                        query.replace(b'github.com',b'evil.example'),
                        query.replace(b'capability[]=state',b'capability[]=unknown'),
                        query.replace(b'\n\n',b'\nhost=github.com\n\n')):
            with self.assertRaises(ValueError):credential(['get'],changed,self.env)
    def test_group_readable_or_symlinked_token_is_refused(self):
        query=b'protocol=https\nhost=github.com\npath=test/fixture.git\n'
        self.file.chmod(0o644)
        with self.assertRaises(ValueError):credential(['get'],query,self.env)
        self.file.chmod(0o600);link=self.root/'link';link.symlink_to(self.file)
        with self.assertRaises(ValueError):credential(['get'],query,{**self.env,'FACTORY_GIT_TOKEN_FILE':str(link)})
