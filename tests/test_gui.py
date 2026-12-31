"""Requires Tk display: xvfb-run -a python -m unittest -v test_gui on Linux."""
import unittest,time
from unittest.mock import patch
from app import App
from core import sample_factory
class GuiTest(unittest.TestCase):
    def setUp(self):self.app=App();self.app.update();self.app.p=sample_factory();self.app.update_rows()
    def tearDown(self):self.app.destroy()
    def fresh(self):self.app.latest=([1,6235,6867,4099,3194,0],0,time.monotonic())
    def wait_layout(self, predicate, app, label):
        # A window manager may process Configure events asynchronously.
        deadline=time.monotonic()+3
        while time.monotonic()<deadline:
            app.update_idletasks()
            app.update()
            if predicate():
                return
            time.sleep(.02)
        self.fail("{}: window={}, sidebar={}, content={}, canvas={}".format(
            label, app.winfo_width(), app.sidebar.winfo_width(),
            app.content.winfo_width(), app.canvas.winfo_width()))

    def test_navigation_and_resize(self):
        a=self.app
        self.assertEqual([a.nb.tab(t,'text') for t in a.nb.tabs()],
                         ['Arm','SPAT Test','Cube Test','Solve & validate'])
        a.nb.select(0)
        a.geometry('1190x790')
        self.wait_layout(lambda: a.canvas.winfo_ismapped() and
                         a.sidebar.winfo_width()==195 and a.canvas.winfo_width()>1,
                         a, 'initial expanded layout')
        before=a.canvas.winfo_width()
        content_before=a.content.winfo_width()
        a.toggle_nav()
        self.wait_layout(lambda: a.sidebar.winfo_width()==52 and
                         a.content.winfo_width()>content_before and
                         a.canvas.winfo_width()>before, a, 'collapsed layout')
        self.assertFalse(a.nav_expanded)
        # Require essentially all recovered navigation width to reach the arm.
        self.assertGreaterEqual(a.canvas.winfo_width()-before, 140)
        a.toggle_nav()
        self.wait_layout(lambda: a.sidebar.winfo_width()==195 and
                         a.content.winfo_width()==content_before and
                         a.canvas.winfo_width()==before, a, 'restored layout')
        self.assertTrue(a.nav_expanded)
    def test_capture_routing_and_delete(self):
        a=self.app;self.fresh();a.nb.select(0);a.capture();self.assertEqual(len(a.rows),0);a.nb.select(1);a.capture();a.nb.select(2);a.capture();self.assertEqual([r['kind'] for r in a.rows],['seat','face']);self.assertEqual(len(a.tables['seat'].get_children()),1);self.assertEqual(len(a.tables['face'].get_children()),1);a.tables['seat'].selection_set('0');a.delete('seat');self.assertEqual([r['kind'] for r in a.rows],['face']);self.assertEqual(len(a.tables['face'].get_children()),1)
    def test_stale_sample_rejected(self):
        a=self.app;a.nb.select(1);a.latest=([0]*6,0,time.monotonic()-5)
        with patch('app.messagebox.showwarning') as warn:a.capture();warn.assert_called_once()
        self.assertFalse(a.rows)
    def test_report_invalidation(self):
        a=self.app;a.report={'old':True};a.corrected=a.p;self.fresh();a.capture('seat');self.assertIsNone(a.report);self.assertIsNone(a.corrected);self.assertIn('No current calibration candidate',a.out.get('1.0','end'))
if __name__=='__main__':unittest.main()
