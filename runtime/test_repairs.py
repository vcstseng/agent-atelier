"""Regression checks with synthetic stores; no model invocation or private data."""
from pathlib import Path
import importlib.util,json,os,subprocess,sys,tempfile,unittest
from unittest.mock import patch
ENGINE=Path(__file__).with_name('engine.py')
spec=importlib.util.spec_from_file_location('repaired_engine',ENGINE);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class Repairs(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
  (self.root/'skills').mkdir();(self.root/'skills/catalog.json').write_text('{}')
  self.patches=[patch.object(m,'ROOT',self.root),patch.object(m,'compose',lambda a,s:'SYNTHETIC CORE')]
  for p in self.patches:p.start()
  self.s=m.Store(self.root/'state','test')
 def tearDown(self):
  for p in reversed(self.patches):p.stop()
  self.tmp.cleanup()
 def turn(self,helpful=True,reply='Synthetic answer'):
  p=self.s.prepare('seneca',[],'Synthetic user')
  t=self.s.commit(p['sessionId'],{'runId':p['runId'],'reply':reply,'adapter':'synthetic-test'})
  if helpful is not None:self.s.feedback(p['sessionId'],t['turnId'],'Synthetic feedback',helpful)
  return {'session':p['sessionId'],'turn':t['turnId']}
 def candidate(self,refs=None,reviewed=True):return self.s.experience('seneca','Synthetic method',refs or [self.turn(),self.turn()],reviewed)['id']
 def test_stale_abort_cannot_cancel_new_run(self):
  p=self.s.prepare('seneca',[],'one');self.s.abort(p['sessionId'],p['runId'])
  q=self.s.prepare('seneca',[],'two',p['sessionId'])
  with self.assertRaisesRegex(ValueError,'Abort does not match'):self.s.abort(p['sessionId'],p['runId'])
  self.assertEqual(self.s.load()['sessions'][p['sessionId']]['pending']['runId'],q['runId'])
 def test_distinct_feedback_and_source_review_required(self):
  ref=self.turn();e=self.candidate([ref,ref])
  with self.assertRaisesRegex(ValueError,'two distinct'):self.s.promote(e,True)
  self.s.revise_evidence(e,[ref,self.turn()],False)
  with self.assertRaisesRegex(ValueError,'source relevance'):self.s.promote(e,True)
  self.s.revise_evidence(e,[ref,self.turn()],True)
  self.assertEqual(self.s.promote(e,True)['status'],'confirmed')
 def test_negative_feedback_cannot_promote(self):
  e=self.candidate([self.turn(),self.turn(),self.turn(False)])
  with self.assertRaisesRegex(ValueError,'Negative'):self.s.promote(e,True)
 def test_unrelated_candidate_keeps_receipts_after_retraction(self):
  a=self.candidate();b=self.candidate();self.s.retract(a)
  self.assertEqual(sum(len(x['turns']) for x in self.s.load()['sessions'].values()),0)
  self.assertEqual(self.s.promote(b,True)['status'],'confirmed')
  self.assertNotIn('Synthetic answer',json.dumps(self.s.load()['experiences'][b]))
 def test_transitive_retraction_stops_derived_recall(self):
  a=self.candidate();self.s.promote(a,True)
  b=self.candidate();self.s.promote(b,True)
  c=self.candidate();self.s.promote(c,True)
  affected=self.s.retract(a)['affectedExperiences']
  self.assertEqual(set(affected),{a,b,c})
  self.assertEqual(self.s.prepare('seneca',[],'next')['memoryUsed'],[])
 def test_negative_source_retracts_dependents(self):
  refs=[self.turn(),self.turn()];a=self.candidate(refs);self.s.promote(a,True)
  b=self.candidate();self.s.promote(b,True)
  self.s.feedback(refs[0]['session'],refs[0]['turn'],'No longer helpful',False)
  self.assertEqual(self.s.load()['experiences'][b]['status'],'retracted')
 def test_retracted_capacity_is_reusable(self):
  refs=[self.turn(),self.turn()]
  keys=[self.candidate(refs) for _ in range(40)]
  with self.assertRaisesRegex(ValueError,'more than40'):self.candidate(refs)
  for key in keys:self.s.retract(key)
  self.assertTrue(self.candidate())
 def test_correction_and_deletion_remove_old_history_and_pending(self):
  f=self.s.remember('OLD_PERSONAL',True)['id'];self.turn(reply='OLD_PERSONAL')
  p=self.s.prepare('seneca',[],'pending')
  self.s.remember('NEW_PERSONAL',True,record_id=f)
  with self.assertRaises(ValueError):self.s.commit(p['sessionId'],{'runId':p['runId'],'reply':'stale','adapter':'fixture'})
  q=self.s.prepare('seneca',[],'next');self.assertNotIn('OLD_PERSONAL',json.dumps(q));self.assertIn('NEW_PERSONAL',json.dumps(q))
  self.s.forget(f);r=self.s.prepare('seneca',[],'after delete')
  self.assertNotIn('PERSONAL',json.dumps(r));self.assertNotIn('PERSONAL',self.s.path.read_text())
 def test_legacy_unreviewed_experience_is_not_silently_recalled(self):
  key=self.candidate();self.s.promote(key,True)
  d=self.s.load();del d['experiences'][key]['sourcesReviewed'];m.write_atomic(self.s.path,d)
  self.assertEqual(self.s.load()['experiences'][key]['status'],'needs-review')
  self.assertEqual(self.s.prepare('seneca',[],'next')['memoryUsed'],[])
 def test_history_dependency_survives_current_recall_eviction(self):
  a=self.candidate();self.s.promote(a,True)
  ref=self.turn();session=ref['session']
  for i in range(6):self.s.remember('Synthetic unrelated fact '+str(i),True)
  refs=[]
  for i in range(2):
   p=self.s.prepare('seneca',[],'history still in context',session)
   self.assertFalse(any(x['id']==a for x in p['memoryUsed']))
   t=self.s.commit(session,{'runId':p['runId'],'reply':'derived synthetic response','adapter':'test'})
   self.s.feedback(session,t['turnId'],'helpful',True);refs.append({'session':session,'turn':t['turnId']})
  b=self.candidate(refs);self.s.promote(b,True);self.s.retract(a)
  self.assertEqual(self.s.load()['experiences'][b]['status'],'retracted')
 def test_legacy_downgrade_invalidates_pending_and_blocks_old_context(self):
  a=self.candidate();self.s.promote(a,True);ref=self.turn()
  p=self.s.prepare('seneca',[],'pending legacy',ref['session'])
  d=self.s.load();del d['experiences'][a]['sourcesReviewed'];m.write_atomic(self.s.path,d)
  with self.assertRaisesRegex(ValueError,'Memory changed'):self.s.commit(p['sessionId'],{'runId':p['runId'],'reply':'legacy response','adapter':'test'})
  self.s.abort(p['sessionId'],p['runId'])
  with self.assertRaisesRegex(ValueError,'unreviewed method'):self.s.prepare('seneca',[],'continue old',p['sessionId'])
  self.assertEqual(self.s.prepare('seneca',[],'new session')['memoryUsed'],[])
 def test_inactive_method_in_sources_cannot_be_reintroduced_as_new_method(self):
  a=self.candidate();self.s.promote(a,True);refs=[self.turn(),self.turn()]
  d=self.s.load();del d['experiences'][a]['sourcesReviewed'];m.write_atomic(self.s.path,d)
  b=self.candidate(refs)
  with self.assertRaisesRegex(ValueError,'unreviewed or retracted'):self.s.promote(b,True)
  self.assertFalse(any(x['id']==b for x in self.s.prepare('seneca',[],'fresh')['memoryUsed']))
 def test_crash_releases_os_lock_and_orphan_tmp_is_cleaned(self):
  key=self.s.remember('PRIVATE_CRASH_MARKER',True)['id']
  code="""import importlib.util,sys,os
from pathlib import Path
sp=importlib.util.spec_from_file_location('e',sys.argv[1]);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
s=m.Store(Path(sys.argv[2]),'test')
m.os.replace=lambda *args:os._exit(23)
with s.transaction() as d:d['events'].append({'crash':'injected'})
"""
  r=subprocess.run([sys.executable,'-B','-c',code,str(ENGINE),str(self.root/'state')],capture_output=True)
  self.assertEqual(r.returncode,23);self.assertTrue(list(self.s.directory.glob('state.json.*.tmp')))
  self.s.forget(key)
  self.assertEqual(list(self.s.directory.glob('state.json.*.tmp')),[])
  self.assertNotIn('PRIVATE_CRASH_MARKER',self.s.path.read_text())
 def test_live_os_lock_is_never_stolen(self):
  code="""import importlib.util,sys,time
from pathlib import Path
sp=importlib.util.spec_from_file_location('e',sys.argv[1]);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
with m.user_lock(Path(sys.argv[2])):
 print('LOCKED',flush=True);time.sleep(30)
"""
  proc=subprocess.Popen([sys.executable,'-B','-c',code,str(ENGINE),str(self.s.directory)],stdout=subprocess.PIPE,text=True)
  try:
   self.assertEqual(proc.stdout.readline().strip(),'LOCKED')
   with self.assertRaisesRegex(ValueError,'Another write'):self.s.remember('should not write',True)
  finally:proc.terminate();proc.wait(timeout=5);proc.stdout.close()
  self.s.remember('after process exit',True)

if __name__=='__main__':unittest.main()
