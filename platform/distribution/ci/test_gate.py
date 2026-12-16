import unittest
import gate
import subprocess
from unittest import mock


class Approval(unittest.TestCase):
    def setUp(self):
        self.context = dict(GITHUB_REPOSITORY=gate.REPO, GITHUB_REPOSITORY_ID='1497718558',
                            GITHUB_REF='refs/heads/main', GITHUB_SHA='main-sha', GITHUB_RUN_ID='42',
                            GITHUB_EVENT_NAME='workflow_dispatch', GITHUB_RUN_ATTEMPT='1',
                            RELEASE_REQUESTED='true')
        self.rules = dict(type='required_reviewers',
                          reviewers=[dict(type='User', reviewer=dict(id=gate.OWNER))])
        self.env = dict(id=gate.ENVIRONMENT, can_admins_bypass=False,
                        deployment_branch_policy=dict(custom_branch_policies=True, protected_branches=False),
                        protection_rules=[self.rules])
        self.policy = dict(total_count=1, branch_policies=[dict(type='branch', name='main')])
        self.approval = dict(state='approved', user=dict(id=gate.OWNER),
                             environments=[dict(id=gate.ENVIRONMENT)])
        self.responses = {'commits/main': dict(sha='main-sha'), 'environments/release': self.env,
                          'environments/release/deployment-branch-policies': self.policy,
                          'actions/runs/42/approvals': [self.approval]}

    def check(self):
        gate.verify(self.context, self.responses.__getitem__)

    def test_owner(self):
        self.check()

    def test_owner_cannot_override_licence_hold(self):
        with self.assertRaisesRegex(SystemExit, 'hold pending independent review'):
            gate.authorize(self.context,self.responses.__getitem__)

    def test_owner_required_before_licence_check(self):
        self.approval['state'] = 'rejected'
        with mock.patch.object(subprocess,'run') as run:
            with self.assertRaises(SystemExit):
                gate.authorize(self.context,self.responses.__getitem__)
            run.assert_not_called()

    def test_fail_closed(self):
        for obj, key, value in [
            (self.context, 'RELEASE_REQUESTED', 'false'), (self.context, 'GITHUB_RUN_ATTEMPT', '2'),
            (self.context, 'GITHUB_EVENT_NAME', 'pull_request'), (self.context, 'GITHUB_SHA', 'old'),
            (self.context, 'GITHUB_REF', 'refs/tags/main'), (self.env, 'can_admins_bypass', True),
            (self.env, 'id', 7), (self.rules, 'reviewers', []), (self.policy, 'total_count', 2),
            (self.policy['branch_policies'][0], 'type', 'tag'), (self.approval, 'state', 'rejected'),
            (self.approval, 'user', dict(id=7)), (self.approval, 'environments', []),
            (self.responses, 'actions/runs/42/approvals', [])]:
            with self.subTest(key=key):
                original, obj[key] = obj[key], value
                with self.assertRaises(SystemExit):
                    self.check()
                obj[key] = original


if __name__ == '__main__':
    unittest.main()
