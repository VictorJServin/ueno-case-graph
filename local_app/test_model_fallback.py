import io
import json
import unittest
import urllib.error
from unittest.mock import patch
from agent import call_model, Job, CPU_FALLBACK_MODELS


class ModelFallbackTests(unittest.TestCase):
    def test_cuda_error_retries_once_on_cpu_without_losing_prompt(self):
        model='test-cuda-fallback';job=Job('test',model,[])
        messages=[{'role':'user','content':'Use this evidence [E1].'}]
        error=urllib.error.HTTPError('http://127.0.0.1:11434/api/chat',500,'runner failed',{},io.BytesIO(b'{"error":"CUDA initialization failed"}'))
        response=io.BytesIO(b'{"message":{"role":"assistant","content":"Answer [E1]."}}\n')
        try:
            with patch('agent.urllib.request.urlopen',side_effect=[error,response]) as opened:
                result=call_model(messages,model,job)
            self.assertEqual(result['content'],'Answer [E1].')
            self.assertEqual(opened.call_count,2)
            first=json.loads(opened.call_args_list[0].args[0].data)
            second=json.loads(opened.call_args_list[1].args[0].data)
            self.assertNotIn('num_gpu',first['options'])
            self.assertEqual(second['options']['num_gpu'],0)
            self.assertEqual(first['messages'],second['messages'])
            self.assertEqual(first['tools'],second['tools'])
            self.assertTrue(any(e['title']=='Using CPU fallback' for e in job.events))
        finally:CPU_FALLBACK_MODELS.discard(model)

    def test_other_http_errors_are_not_retried_as_cuda_failures(self):
        error=urllib.error.HTTPError('http://127.0.0.1:11434/api/chat',404,'missing',{},io.BytesIO(b'{"error":"model missing"}'))
        with patch('agent.urllib.request.urlopen',side_effect=error) as opened:
            with self.assertRaisesRegex(RuntimeError,'HTTP 404'):call_model([], 'test-missing',Job('test','test-missing',[]))
        self.assertEqual(opened.call_count,1)
