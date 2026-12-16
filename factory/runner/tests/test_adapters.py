import json
from contextlib import nullcontext
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from support import payload, outcome
from factory_runner.contracts import digest, attempt_uuid, validate
from factory_runner.github import GitHub, jsjson
from factory_runner.config import diagnostic, private
from factory_runner.git import Git

class GitHubContract(unittest.TestCase):
    def setUp(self):
        self.p=payload(); p=self.p
        issue={'number':1,'user':{'id':7},'state':'open','labels':[{'name':'Building'}],'title':'Fixture','body':'source'}
        source=jsjson({'title':issue['title'],'body':issue['body'],'owner_comments':[]})
        p['source']['source_digest']=digest(source)
        text=p['specification']; meta={'issue_number':1,'source_digest':digest(source),'captured_comment_ids':[],
          'last_included_owner_comment_id':0,'content_sha256':digest(text),'prompt_version':'v3','source_key':f'1:{digest(source)}:0:v3'}
        comment={'id':12,'user':{'id':7},'body':'<!-- factory:refinement:v1 '+jsjson(meta)+' -->\n'+text,
                 'created_at':'2026-11-27T09:00:00Z','updated_at':'2026-11-27T09:00:00Z'}
        p['source']['refinement_body_sha256']=digest(comment['body'])
        events=[{'id':42,'event':'labeled','label':{'name':'Approved'},'actor':{'id':7},'created_at':'2026-11-27T10:00:00Z'},
                {'id':43,'event':'unlabeled','label':{'name':'Approved'},'actor':{'id':7},'created_at':'2026-11-27T11:00:00Z'}]
        self.data={'issues/1':issue,'issues/1/comments?per_page=100&page=1':[comment],
                   'issues/1/events?per_page=100&page=1':events}
        marker={'id':13,'user':{'id':7},'body':'<!-- factory:attempt:v3 '+jsjson({'repository':p['repository'],'issue':1,'attempt':attempt_uuid(p),'initial_approval':42,'specification_digest':p['source']['specification_digest'],'protocol_version':2,'execution_backend':'docker-v1','source_digest':p['source']['source_digest']})+' -->\nBuild',
          'created_at':'2026-11-27T11:00:00Z','updated_at':'2026-11-27T11:00:00Z'}
        self.data['issues/1/comments?per_page=100&page=1'].append(marker)
        self.gh=GitHub(SimpleNamespace(repository='test/fixture',owner_id=7),lambda path:self.data[path])
    def test_fresh_then_source_edited(self):
        self.assertTrue(self.gh.verify(self.p))
        self.data['issues/1']['body']='edited'
        with self.assertRaises(ValueError): self.gh.verify(self.p)
    def test_nonowner_and_ambiguous_approval(self):
        self.data['issues/1']['user']['id']=8
        with self.assertRaises(ValueError): self.gh.verify(self.p)
        self.data['issues/1']['user']['id']=7
        self.data['issues/1/events?per_page=100&page=1'][-1]['event']='labeled'
        with self.assertRaises(ValueError): self.gh.verify(self.p)
    def test_pagination_and_duplicate_detection(self):
        pages={'x?per_page=100&page=1':[{'id':i} for i in range(100)],'x?per_page=100&page=2':[{'id':100}]}
        self.gh.read=pages.__getitem__; self.assertEqual(len(self.gh.pages('x')),101)
        pages['x?per_page=100&page=2']=[{'id':0}]
        with self.assertRaises(ValueError): self.gh.pages('x')
    def test_canonical_authorization(self):
        p=payload(); p['authorization']['id']='another-id'
        with self.assertRaises(ValueError): validate('reservation',p)

    def _posted_current_question(self):
        from factory_runner.questions import question_body
        id=attempt_uuid(self.p)
        a={'id':id,'payload':self.p,'result':{'id':id+'-result','question':{'text':'Which format?','context':'Approved format only.'}}}
        body=question_body(a)
        q={'id':80,'body':body,'user':{'id':7},'created_at':'2026-11-27T11:30:00Z','updated_at':'2026-11-27T11:30:00Z'}
        self.data['issues/1/comments?per_page=100&page=1'].append(q)
        return q,body

    def test_current_question_publication_still_requires_exact_attempt_marker(self):
        q,body=self._posted_current_question()
        with self.assertRaises(ValueError):self.gh.verify(self.p)
        self.assertTrue(self.gh.verify(self.p,published_question=body))
        with self.assertRaises(ValueError):self.gh.verify(self.p,published_question=body,require_marker=False)
        self.data['issues/1/comments?per_page=100&page=1'].pop(1)
        with self.assertRaises(ValueError):self.gh.verify(self.p,published_question=body)

    def test_initial_admission_cannot_use_publication_exception(self):
        q,body=self._posted_current_question()
        self.data['issues/1']['labels']=[{'name':'Approved'}]
        self.data['issues/1/events?per_page=100&page=1'].pop()
        with self.assertRaisesRegex(ValueError,'question continuation'):
            self.gh.verify(self.p,building=False,published_question=body)

    def test_foreign_edited_duplicate_question_or_changed_source_refuses_publication(self):
        from copy import deepcopy
        for problem in ('foreign','edited','duplicate','other_attempt','source','approval'):
            with self.subTest(problem=problem):
                self.setUp();q,body=self._posted_current_question()
                if problem=='foreign':q['user']['id']=8
                elif problem=='edited':q['updated_at']='2026-11-27T11:31:00Z'
                elif problem=='duplicate':self.data['issues/1/comments?per_page=100&page=1'].append({**deepcopy(q),'id':81})
                elif problem=='other_attempt':q['body']=q['body'].replace(attempt_uuid(self.p),'f'*36)
                elif problem=='source':self.data['issues/1']['body']='Changed source'
                else:self.data['issues/1/events?per_page=100&page=1'][0]['actor']['id']=8
                with self.assertRaises(ValueError):self.gh.verify(self.p,published_question=body)

    def test_derived_launch_rechecks_original_approval_and_exact_consumed_answer(self):
        from copy import deepcopy
        from factory_runner.questions import answer_claim, question_body
        p=deepcopy(self.p);id=attempt_uuid(p)
        a={'id':id,'payload':p,'result':{'id':id+'-result','question':{'text':'Which format?','context':'Choose approved format.'}}}
        question={'id':80,'body':question_body(a),'user':{'id':7},'created_at':'2026-11-27T11:00:00Z','updated_at':'2026-11-27T11:00:00Z'}
        answer={'id':90,'body':f'answer {id}-q1: Use JSON.\nscope: unchanged','user':{'id':7},'created_at':'2026-11-27T12:00:00Z','updated_at':'2026-11-27T12:00:00Z'}
        comments=self.data['issues/1/comments?per_page=100&page=1'];comments.extend([question,answer])
        claim=answer_claim(a,comments,7)
        p.update(predecessor=id,continuation=claim['continuation'])
        p['authorization']={'id':claim['authorization_id'],'kind':'answer','initial_approval_event':42,'approved_entered_at':'2026-11-27T13:00:00Z','references':[42,90],'approval_event':101}
        events=self.data['issues/1/events?per_page=100&page=1']
        events.extend([{'id':101,'event':'labeled','label':{'name':'Approved'},'actor':{'id':7},'created_at':'2026-11-27T13:00:00Z'}, {'id':102,'event':'unlabeled','label':{'name':'Approved'},'actor':{'id':7},'created_at':'2026-11-27T14:00:00Z'}])
        comments.append({'id':99,'user':{'id':7},'body':'<!-- factory:attempt:v3 '+jsjson({'repository':p['repository'],'issue':1,'attempt':attempt_uuid(p),'initial_approval':42,'specification_digest':p['source']['specification_digest'],'protocol_version':2,'execution_backend':'docker-v1','source_digest':p['source']['source_digest']})+' -->\nBuild','created_at':'2026-11-27T14:00:00Z','updated_at':'2026-11-27T14:00:00Z'})
        self.assertTrue(self.gh.verify(p,marker_id=99))
        original=answer['body'];answer['body']='deleted/edited'
        with self.assertRaises(ValueError):self.gh.verify(p,marker_id=99)
        answer['body']=original;comments.append({**answer,'id':91})
        with self.assertRaises(ValueError):self.gh.verify(p,marker_id=99)
