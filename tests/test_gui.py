"""Requires Tk display: xvfb-run -a python -m unittest -v test_gui on Linux."""
import unittest,time
from unittest.mock import Mock, patch
from app import App
from core import sample_factory
class NavLayoutContractTest(unittest.TestCase):
    def test_place_layout_requests(self):
        # Verify the exact geometry passed to Tk without requiring a display.
        app=Mock()
        for expanded,width in ((True,195),(False,52),(True,195)):
            app.nav_expanded=expanded
            App.layout_navigation(app)
            app.sidebar.place.assert_called_with(x=0,y=0,width=width,relheight=1)
            app.content.place.assert_called_with(x=width+8,y=0,relwidth=1,
                                                 width=-(width+8),relheight=1)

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

        def layout_is(width):
            return (a.canvas.winfo_ismapped() and a.canvas.winfo_width()>1
                    and a.sidebar.winfo_width()==width
                    and a.content.winfo_x()==width+8
                    and a.content.winfo_width()==a.workspace.winfo_width()-width-8)

        self.wait_layout(lambda: layout_is(195), a, 'initial expanded layout')
        # The Windows runner can constrain 1190px to 1028px. Compare canvas
        # width relative to the actual workspace, rather than window size.
        initial=a.canvas.winfo_width()-a.workspace.winfo_width()
        for _ in range(2):
            a.nav_toggle.invoke()
            self.wait_layout(lambda: layout_is(52) and
                             a.canvas.winfo_width()-a.workspace.winfo_width()>=initial+140,
                             a, 'collapsed layout')
            self.assertFalse(a.nav_expanded)
            a.nav_toggle.invoke()
            self.wait_layout(lambda: layout_is(195) and
                             abs(a.canvas.winfo_width()-a.workspace.winfo_width()-initial)<=3,
                             a, 'restored layout')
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
