"""Fresh GET retry is bounded; cached unknown reads expire; durable writes never replay."""
import unittest
from unittest.mock import Mock
import test_github_broker as fixtures
from factory_runner.github_broker import Broker


class ReadRetry(unittest.TestCase):
    setUp=fixtures.BrokerContracts.setUp
    request=fixtures.BrokerContracts.request
    write=fixtures.BrokerContracts.write

    def test_paginated_read_recovers_from_one_transient_failure_and_caches_complete_page(self):
        for failure in (TimeoutError('private detail'),ConnectionResetError('private detail'),(500,None),(502,None),(503,None),(504,None)):
            with self.subTest(failure=type(failure).__name__):
                request=self.request(arguments={'issue_number':1,'page':4,'per_page':2})
                self.remote.request=Mock(side_effect=[failure,(200,[{'id':9,'body':'fixture'}])])
                result=self.broker.execute(request,role='orchestrator')
                self.assertEqual(result['state'],'confirmed');self.assertEqual(result['pagination'],{'page':4,'per_page':2,'complete':True,'next_page':None})
                self.assertEqual(self.remote.request.call_count,2)
                self.assertEqual(self.broker.execute(request,role='orchestrator'),result)
                self.assertEqual(self.remote.request.call_count,2)

    def test_exhaustion_is_cached_locally_but_restart_can_retry_a_fresh_read(self):
        for failure in (TimeoutError('private detail'),(503,None)):
            with self.subTest(failure=type(failure).__name__):
                request=self.request();self.remote.request=Mock(side_effect=[failure,failure])
                result=self.broker.execute(request,role='orchestrator')
                self.assertEqual(result['state'],'unknown');self.assertIsNone(result['data']);self.assertIsNone(result['pagination'])
                self.assertNotIn('private detail',str(result));self.assertEqual(self.remote.request.call_count,2)
                self.assertEqual(self.broker.execute(request,role='orchestrator'),result)
                self.assertEqual(self.remote.request.call_count,2)
                restarted=Broker(self.ledger,'test/fixture',7,self.remote)
                self.remote.request=Mock(return_value=(200, []))
                self.assertEqual(restarted.execute(request,role='orchestrator')['state'],'confirmed')
                self.assertEqual(self.remote.request.call_count,1)

    def test_auth_rate_limit_redirect_and_malformed_response_are_not_retried(self):
        for failure in ((401,None),(403,None),(404,None),(429,None),(302,None),ValueError('bad response')):
            with self.subTest(failure=str(failure)):
                self.remote.request=Mock(side_effect=[failure]);result=self.broker.execute(self.request(),role='orchestrator')
                self.assertNotEqual(result['state'],'confirmed');self.assertEqual(self.remote.request.call_count,1)
        self.remote.request=Mock(return_value=(200,{'not':'a page'}))
        self.assertEqual(self.broker.execute(self.request(),role='orchestrator')['failure_code'],'invalid_response')
        self.assertEqual(self.remote.request.call_count,1)

    def test_post_and_delete_never_retry_on_transport_or_server_failure(self):
        for operation in ('post_comment','remove_state'):
            for failure in (TimeoutError('private detail'),(500,None),(503,None)):
                with self.subTest(operation=operation,failure=type(failure).__name__):
                    request=self.write();request['effect']['guard_execution_id']=request['request_id']
                    if operation=='remove_state':request.update(operation=operation,arguments={'issue_number':1,'from_state':'Building','to_state':'Stuck'})
                    self.remote.request=Mock(side_effect=[failure]);result=self.broker.execute(request,role='orchestrator')
                    self.assertEqual(result['state'],'unknown');self.assertEqual(self.remote.request.call_count,1)
                    self.assertEqual(self.broker.execute(request,role='orchestrator'),result)
                    self.assertEqual(self.remote.request.call_count,1)

    def test_read_failure_categories_are_bounded_cached_and_never_durable(self):
        for error,code in [(TimeoutError('PRIVATE'), 'timeout'),(ConnectionError('PRIVATE'),'connection'),(ValueError('PRIVATE'),'invalid_response'),(RuntimeError('PRIVATE'),'unavailable')]:
            with self.subTest(code=code):
                request=self.request();self.remote.request=Mock(side_effect=error)
                result=self.broker.execute(request,role='orchestrator')
                self.assertEqual(result['failure_code'],code);self.assertNotIn('PRIVATE',str(result))
                self.assertEqual(self.broker.execute(request,role='orchestrator'),result)
                with self.ledger.connect() as c:self.assertEqual(c.execute("SELECT count(*) FROM advanced_events WHERE identity=?",(request['request_id'],)).fetchone()[0],0)
