import tkinter as tk
from tkinter import ttk,messagebox,filedialog
from pathlib import Path
import json,threading,queue,time,copy,sys
import numpy as np
from core import *
ROOT=Path(__file__).resolve().parent / 'assets'
FACES=json.loads((ROOT/'faces.json').read_text(encoding='utf-8'))
class App(tk.Tk):
    def __init__(self):
        super().__init__(); self.title('MicroScribe Calibration Lab | Prototype 0.3.2'); self.geometry('1190x790'); self.minsize(960,650)
        self.p=None; self.corrected=None; self.report=None; self.info={}; self.rows=[]; self.latest=None; self.events=queue.Queue(); self.stop=threading.Event(); self.worker=None; self.sim=False; self.busy=False; self.last_button=0; self.nav_expanded=True; self.arm_points=None
        self.option_add('*Font',('Segoe UI',10)); self.configure(bg='#101e30'); style=ttk.Style(self); style.theme_use('clam'); style.configure('.',background='#14273b',foreground='#e4edf8',fieldbackground='#0d1c2d'); style.configure('TButton',padding=6,background='#24465f');style.map('TButton',background=[('active','#315979')]);style.configure('Treeview',rowheight=25,background='#102136',fieldbackground='#102136',foreground='#e4edf8');style.configure('Treeview.Heading',background='#24465f',foreground='#e4edf8');style.map('Treeview',background=[('selected','#166bc7')]);style.configure('TCombobox',foreground='#e4edf8',fieldbackground='#102136');style.map('TCombobox',fieldbackground=[('readonly','#102136')],foreground=[('readonly','#e4edf8')])
        top=tk.Frame(self,bg='#17324a',padx=16,pady=12);top.pack(fill='x');tk.Label(top,text='MICROSCRIBE / CALIBRATION LAB',fg='white',bg='#17324a',font=('Segoe UI',18,'bold')).pack(side='left'); self.nav_toggle=tk.Button(top,text='☰  Hide menu',command=self.toggle_nav,bg='#24465f',fg='white',activebackground='#315979',activeforeground='white',relief='flat',padx=10,pady=4);self.nav_toggle.pack(side='left',padx=18);self.status=tk.Label(top,text='OFFLINE',fg='#f8d995',bg='#17324a');self.status.pack(side='right')
        bar=ttk.Frame(self,padding=10);bar.pack(fill='x');ttk.Label(bar,text='COM port').pack(side='left');self.port=ttk.Combobox(bar,width=13);self.port.pack(side='left',padx=5);self.refresh();ttk.Button(bar,text='Refresh',command=self.refresh).pack(side='left');self.baud=ttk.Combobox(bar,width=10,values=[9600,19200,38400,57600,115200],state='readonly');self.baud.set('38400');self.baud.pack(side='left',padx=5);ttk.Button(bar,text='Connect',command=self.connect).pack(side='left');ttk.Button(bar,text='Disconnect',command=self.disconnect).pack(side='left',padx=4);ttk.Button(bar,text='Synthetic demo',command=self.demo).pack(side='left');ttk.Button(bar,text='Open session',command=self.load).pack(side='right');ttk.Button(bar,text='Save session',command=self.save).pack(side='right',padx=4)
        self.device=ttk.Label(self,text='Home arm with standard stylus before connecting. Close MUS first.',padding=(12,4));self.device.pack(fill='x'); self.workspace=ttk.Frame(self);self.workspace.pack(fill='both',expand=True,padx=8,pady=8)
        # Explicit grid columns prevent platform-specific pack negotiation from
        # allocating the same notebook width when the navigation collapses.
        self.workspace.grid_rowconfigure(0,weight=1)
        self.workspace.grid_columnconfigure(0,weight=0,minsize=203)
        self.workspace.grid_columnconfigure(1,weight=1)
        self.sidebar=tk.Frame(self.workspace,bg='#17324a',width=195)
        self.sidebar.grid(row=0,column=0,sticky='nsew',padx=(0,8))
        self.sidebar.pack_propagate(False)
        self.content=ttk.Frame(self.workspace)
        self.content.grid(row=0,column=1,sticky='nsew')
        self.content.grid_columnconfigure(0,weight=1)
        self.content.grid_rowconfigure(1,weight=1)
        self.content.grid_propagate(False)
        style.layout('TNotebook.Tab',[])
        self.nb=ttk.Notebook(self.content);self.nb.grid(row=1,column=0,sticky='nsew')
        self.nav_items=[('01','Arm'),('02','SPAT Test'),('03','Cube Test'),('04','Solve & validate')];self.nav_buttons=[]
        for i,(short,label) in enumerate(self.nav_items):
            b=tk.Button(self.sidebar,text=f'{short}  {label}',anchor='w',bg='#17324a',fg='white',activebackground='#315979',activeforeground='white',relief='flat',padx=12,pady=12,command=lambda i=i:self.nb.select(i));b.pack(fill='x');self.nav_buttons.append(b)
        self.nb.bind('<<NotebookTabChanged>>',self.sync_nav);self.bind('<Control-b>',self.toggle_nav)
        live=ttk.Frame(self.nb,padding=12);spat=ttk.Frame(self.nb,padding=12);cube=ttk.Frame(self.nb,padding=12);fit=ttk.Frame(self.nb,padding=12)
        for f,t in [(live,'Arm'),(spat,'SPAT Test'),(cube,'Cube Test'),(fit,'Solve & validate')]: self.nb.add(f,text=t)
        self.primary=ttk.Frame(self.content);self.primary.grid(row=0,column=0,sticky='ew')
        for i,t in enumerate(('Arm','SPAT Test','Cube Test')):ttk.Button(self.primary,text=t,command=lambda i=i:self.nb.select(i)).pack(side='left',fill='x',expand=True,padx=3,pady=3)
        self.xyz=tk.StringVar(value='No live sample');ttk.Label(live,text='ARM • Live geometry and encoder readings',font=('Segoe UI',15,'bold')).pack(anchor='w',pady=(0,10));view=ttk.Frame(live);view.pack(fill='both',expand=True)
        view.grid_columnconfigure(0,weight=1)
        view.grid_columnconfigure(1,weight=0)
        view.grid_rowconfigure(0,weight=1)
        drawing=ttk.Frame(view)
        drawing.grid(row=0,column=0,sticky='nsew')
        drawing.pack_propagate(False)
        readings=ttk.Frame(view,width=380)
        readings.grid(row=0,column=1,sticky='ns',padx=(12,0));ttk.Label(readings,textvariable=self.xyz,wraplength=355).pack(anchor='w');self.jtree=ttk.Treeview(readings,columns=('count','angle','step'),show='tree headings',height=5);self.jtree.heading('#0',text='Joint');
        for col,label in [('count','Raw count'),('angle','Angle (°)'),('step','Encoder step (°)')]:self.jtree.heading(col,text=label);self.jtree.column(col,width=85)
        self.jtree.column('#0',width=125);self.jtree.pack(fill='x',pady=8)
        for i,n in enumerate(NAMES):self.jtree.insert('','end',iid=str(i),text=f'J{i+1}  {n}')
        self.canvas=tk.Canvas(drawing,bg='#0d1c2d',width=1,height=310,highlightthickness=1,highlightbackground='#b9c4ce');self.canvas.bind('<Configure>',self.redraw_arm);self.arm_caption=ttk.Label(drawing,text='XZ projection of factory model. Joint positions are calculated, not independently measured.',wraplength=280)
        self.arm_caption.pack(side='bottom',fill='x',pady=4)
        self.canvas.pack(side='top',fill='both',expand=True)
        drawing.bind('<Configure>',lambda e:self.arm_caption.configure(wraplength=max(1,e.width-8)))
        self.geometry_text=tk.StringVar(value='Connect or load a session to read factory geometry.')
        ttk.Label(readings,text='Factory geometry',font=('Segoe UI',12,'bold')).pack(anchor='w',pady=(16,6));ttk.Label(readings,textvariable=self.geometry_text,justify='left').pack(anchor='w')
        self.pedal=tk.BooleanVar(value=False);self.targets={'seat':tk.StringVar(value='P1'),'face':tk.StringVar(value='F1')};self.splits={k:tk.StringVar(value='fit') for k in self.targets};self.tables={};self.summaries={}
        for kind,page,title in [('seat',spat,'SPAT • Single Point Articulation Test'),('face',cube,'Cube Test • Reference surface measurements')]:
            ttk.Label(page,text=title,font=('Segoe UI',15,'bold')).pack(anchor='w',pady=(0,8));controls=ttk.Frame(page);controls.pack(fill='x');ttk.Label(controls,text='Seat ID' if kind=='seat' else 'Face ID').pack(side='left');ttk.Combobox(controls,textvariable=self.targets[kind],values=['P1','P2','P3','P4'] if kind=='seat' else list(FACES),state='normal' if kind=='seat' else 'readonly',width=7).pack(side='left',padx=5);ttk.Combobox(controls,textvariable=self.splits[kind],values=['fit','check'],state='readonly',width=7).pack(side='left');ttk.Button(controls,text='Capture (F8)',command=lambda k=kind:self.capture(k)).pack(side='left',padx=4);ttk.Checkbutton(controls,text='Pedal',variable=self.pedal).pack(side='left');ttk.Button(controls,text='Delete selected',command=lambda k=kind:self.delete(k)).pack(side='right');ttk.Button(controls,text='Solve',command=lambda:self.nb.select(3)).pack(side='right',padx=4)
            ttk.Label(page,text='Hold tip at one fixed physical point; vary arm posture.' if kind=='seat' else 'Keep cube fixed. Touch only flat faces; avoid recesses and edges. CAD dimensions are nominal.').pack(anchor='w',pady=5)
            body=ttk.Frame(page);body.pack(fill='both',expand=True);visual=ttk.Frame(body);visual.pack(side='left',fill='both',expand=True,padx=(0,8));data=ttk.Frame(body);data.pack(side='right',fill='both',expand=True)
            if kind=='seat':
                self.scatter=tk.Canvas(visual,bg='#0d1c2d',width=340,height=260,highlightthickness=0);self.scatter.pack(fill='both',expand=True);self.scatter.bind('<Configure>',lambda e:self.draw_spat());self.targets[kind].trace_add('write',lambda *_:self.draw_spat());self.spat_stats=ttk.Label(visual,text='No captures',justify='left');self.spat_stats.pack(anchor='w',pady=5)
            else:
                try:self.pic=tk.PhotoImage(file=ROOT/'fixture.png').subsample(3,3);ttk.Label(visual,image=self.pic).pack(anchor='center',expand=True)
                except Exception:ttk.Label(visual,text='Fixture image unavailable').pack()
                ttk.Label(visual,text='F1/F2, F3/F4, F5/F6 • nominal 50 mm',wraplength=320).pack(anchor='w')
            table=ttk.Treeview(data,columns=('id','set','x','y','z'),show='headings',selectmode='extended',height=12)
            for col in ('id','set','x','y','z'):table.heading(col,text=col.upper());table.column(col,width=65)
            table.pack(fill='both',expand=True);self.tables[kind]=table;self.summaries[kind]=ttk.Label(data,text='0 samples');self.summaries[kind].pack(anchor='w',pady=6)
        self.bind('<F8>',lambda e:self.capture())
        left=ttk.Frame(fit);left.pack(side='left',fill='y',padx=(0,12));ttk.Label(left,text='SELECT MODEL CORRECTIONS',font=('Segoe UI',11,'bold')).pack(anchor='w');self.options={}
        for i,n in enumerate(PARAMS):
            v=tk.BooleanVar(value=i==0);self.options[n]=v;ttk.Checkbutton(left,text=n,variable=v).pack(anchor='w',pady=2)
        ttk.Label(left,text='Base zero is not identifiable from\nan unregistered fixture. Start with\nupper arm only, then add parameters.').pack(anchor='w',pady=10);ttk.Button(left,text='Run calibration',command=self.solve).pack(fill='x');ttk.Button(left,text='Export candidate report',command=self.export).pack(fill='x',pady=5);ttk.Label(left,text='No firmware writes.\nIndependent verification required.').pack(anchor='w',pady=8)
        self.out=tk.Text(fit,bg='#0d1c2d',fg='#e4edf8',wrap='word',font=('Consolas',10),padx=10,pady=10);self.out.pack(side='right',fill='both',expand=True);self.out.insert('end','Collect measurements, then run calibration.\n');self.out.configure(state='disabled')
        self.tick_id=self.after(80,self.tick);self.protocol('WM_DELETE_WINDOW',self.quit_app)
    def toggle_nav(self,event=None):
        self.nav_expanded=not self.nav_expanded
        width=195 if self.nav_expanded else 52
        self.sidebar.configure(width=width)
        self.workspace.grid_columnconfigure(0,minsize=width+8)
        self.nav_toggle.configure(text='☰  Hide menu' if self.nav_expanded else '☰  Show menu')
        self.sync_nav()
        return 'break'
    def sync_nav(self,event=None):
        if not self.nb.tabs():return
        selected=self.nb.index(self.nb.select())
        for i,(short,label) in enumerate(self.nav_items):
            self.nav_buttons[i].configure(text=f'{short}  {label}' if self.nav_expanded else short,anchor='w' if self.nav_expanded else 'center',padx=12 if self.nav_expanded else 0,bg='#2478b7' if i==selected else '#17324a')
    def refresh(self):
        try:
            from serial.tools.list_ports import comports
            ports=[p.device for p in comports()];self.port['values']=ports
            if ports and not self.port.get():self.port.set(ports[0])
        except ImportError:self.port.set('COM2')
    def reset(self):
        self.rows=[];self.corrected=None;self.report=None;self.latest=None;self.arm_points=None;self.xyz.set('No live sample');
        for i in range(5):self.jtree.item(str(i),values=('—','—','—'))
        self.redraw_arm();self.update_rows()
    def connect(self):
        if self.busy or (self.worker and self.worker.is_alive()):return
        if not self.port.get():messagebox.showerror('Connection','Select a COM port');return
        if self.rows and not messagebox.askyesno('New session','Discard currently loaded samples? Save first if needed.'):return
        self.reset();self.p=None;self.update_rows();self.sim=False;self.stop.clear();self.last_button=0;self.status.config(text='CONNECTING');port,baud=self.port.get(),self.baud.get()
        def run():
            arm=None
            try:
                arm=SerialArm(port,baud);self.events.put(('connected',(arm.p,arm.info)))
                while not self.stop.is_set():
                    counts,b=arm.sample();self.events.put(('sample',(counts,b,time.monotonic())));self.stop.wait(.035)
            except Exception as e:self.events.put(('error',str(e)))
            finally:
                if arm:arm.close()
                self.events.put(('closed',None))
        self.worker=threading.Thread(target=run,daemon=True);self.worker.start()
    def disconnect(self):self.stop.set();self.latest=None;self.last_button=0;self.xyz.set('Offline — no fresh sample')
    def quit_app(self):self.destroy()
    def destroy(self):
        self.stop.set()
        if getattr(self,"tick_id",None) is not None:
            self.after_cancel(self.tick_id);self.tick_id=None
        super().destroy()
    def tick(self):
        try:
            while True:
                typ,data=self.events.get_nowait()
                if typ=='connected':
                    self.p,self.info=data;self.update_rows();self.status.config(text='LIVE / UNVERIFIED');self.device.config(text=' | '.join(f'{k}: {v}' for k,v in self.info.items() if k in ('model','serial','firmware','format')))
                elif typ=='sample' and not self.stop.is_set():
                    self.latest=data;self.show_sample();b=data[1]
                    if self.pedal.get() and b&1 and not self.last_button&1:self.capture()
                    self.last_button=b
                elif typ=='error':self.status.config(text='CONNECTION ERROR');messagebox.showerror('Communication',data)
                elif typ=='closed':self.latest=None;self.xyz.set('Offline — no fresh sample');self.status.config(text='OFFLINE')
                elif typ=='result':self.busy=False;self.corrected,self.report=data;self.show_report()
                elif typ=='fiterror':self.busy=False;messagebox.showerror('Calibration',data)
        except queue.Empty:pass
        self.tick_id=self.after(80,self.tick)
    def show_sample(self):
        if self.p is None or self.latest is None:return
        counts,b,_=self.latest;q=angles(counts,self.p);P=fk(q,self.p,True)[0];raw=P[-1];text='Factory XYZ (mm): '+',  '.join(f'{v:9.3f}' for v in raw)
        if self.corrected and self.report and self.report['candidate_identifiable']:text+='   | Candidate: '+', '.join(f'{v:.3f}' for v in fk(q,self.corrected)[0])
        self.xyz.set(text)
        for i in range(5):self.jtree.item(str(i),values=(counts[i],f'{np.degrees(q[i]):.3f}',f'{360/(self.p["limits"][i]+1):.4f}'))
        self.arm_points=P;self.redraw_arm()
    def redraw_arm(self,event=None):
        c=self.canvas;c.delete('all');w=max(1,c.winfo_width());h=max(1,c.winfo_height())
        if self.arm_points is None:
            c.create_text(w/2,h/2,text='Connect arm or load synthetic demo to view geometry',fill='#7895b1');return
        P=np.asarray(self.arm_points);xz=P[:,[0,2]];lo=xz.min(0);hi=xz.max(0);span=np.maximum(hi-lo,1);mid=(lo+hi)/2
        scale=min(max(w-100,1)/span[0],max(h-80,1)/span[1]);xy=[(w/2+(x-mid[0])*scale,h/2-(z-mid[1])*scale) for x,z in xz]
        ground=h/2+mid[1]*scale
        if 0<=ground<=h:c.create_line(0,ground,w,ground,fill='#d8e0e8')
        for i,(a,b) in enumerate(zip(xy,xy[1:])):c.create_line(*a,*b,width=7,fill='#d66e27' if i==2 else '#416581')
        for x,y in xy:c.create_oval(x-4,y-4,x+4,y+4,fill='#17324a',outline='white')
        if self.latest is None:c.create_text(12,12,text='Offline / example pose',anchor='nw',fill='#7895b1')
    def capture(self,kind=None):
        if self.busy:return
        if kind is None:kind={1:'seat',2:'face'}.get(self.nb.index(self.nb.select()))
        if kind not in self.targets:return
        if self.latest is None or self.p is None or time.monotonic()-self.latest[2]>.5:messagebox.showwarning('Capture','No fresh live encoder sample');return
        target=self.targets[kind].get().strip()
        if not target or (kind=='face' and target not in FACES):messagebox.showwarning('Capture','Enter seat ID or select F1–F6 for face');return
        counts,b,t=self.latest;q=angles(counts,self.p).tolist();self.rows.append(dict(kind=kind,target=target,set=self.splits[kind].get(),q=q,counts=counts,timestamp=time.time()));self.corrected=None;self.report=None;self.update_rows()
    def update_rows(self):
        for kind,table in self.tables.items():
            table.delete(*table.get_children()); rr=[(i,r) for i,r in enumerate(self.rows) if r['kind']==kind]
            if self.p is not None:
                for i,r in rr:table.insert('','end',iid=str(i),values=(r['target'],r['set'],*[f'{v:.3f}' for v in fk(r['q'],self.p)[0]]))
            self.summaries[kind].config(text=f'{len(rr)} captures • {sum(r["set"]=="fit" for _,r in rr)} fit • {sum(r["set"]=="check" for _,r in rr)} check')
        self.geometry_text.set('\n'.join(f'{name}: {self.p[key][i]/unit:.4f}' for name,(key,i,unit,_) in PARAMS.items()) if self.p else 'No factory geometry loaded')
        if self.report is None:self.set_output('No current calibration candidate. Run solver after captures.')
        self.draw_spat()
    def draw_spat(self):
        if not hasattr(self,'scatter') or not hasattr(self,'spat_stats'):return
        c=self.scatter;c.delete('all');w=max(c.winfo_width(),2);h=max(c.winfo_height(),2)
        rows=[r for r in self.rows if r['kind']=='seat' and r['target']==self.targets['seat'].get()]
        if not rows or self.p is None:
            c.create_text(w/2,h/2,text='No SPAT samples for this seat',fill='#94a3b8');self.spat_stats.config(text='No captures');return
        q=np.array([r['q'] for r in rows]);P=fk(q,self.p);D=P-P.mean(0);rad=np.linalg.norm(D,axis=1);span=np.degrees(2*np.pi-np.max(np.diff(np.concatenate([np.sort(q[:,:5]%(2*np.pi),axis=0),np.sort(q[:,:5]%(2*np.pi),axis=0)[:1]+2*np.pi],axis=0),axis=0),axis=0))
        # Orthographic oblique projection of 3D deviations. Equal scale; radial statistics remain 3D.
        uv=np.column_stack((D[:,0]-.5*D[:,1],D[:,2]+.35*D[:,1]));lim=max(.01,float(np.max(np.abs(uv)))*1.2);scale=max(1,min(w,h)-65)/(2*lim)
        c.create_line(20,h/2,w-20,h/2,fill='#7895b1');c.create_line(w/2,28,w/2,h-20,fill='#7895b1');c.create_text(w/2,14,text=f'Factory tip deviations • ±{lim:.3f} mm (projection)',fill='#e4edf8')
        for (x,y),r in zip(uv,rows):
            a,b=w/2+x*scale,h/2-y*scale;c.create_oval(a-4,b-4,a+4,b+4,fill='#60a5fa' if r['set']=='fit' else '#fbbf24',outline='')
        self.spat_stats.config(text=f'{len(rows)} samples | 3D RMS radius {np.sqrt(np.mean(rad**2)):.3f} mm | Max {rad.max():.3f} mm\nAngular coverage: '+ '  '.join(f'J{i+1} {x:.1f}°' for i,x in enumerate(span)))
    def delete(self,kind):
        if self.busy:return
        selected=set(map(int,self.tables[kind].selection()));self.rows=[r for i,r in enumerate(self.rows) if i not in selected];self.corrected=None;self.report=None;self.update_rows()
    def repeat(self):
        if self.p is None:return
        msg=[]
        for t in sorted({r['target'] for r in self.rows if r['kind']=='seat'}):
            q=[r['q'] for r in self.rows if r['kind']=='seat' and r['target']==t];P=fk(q,self.p);e=np.linalg.norm(P-P.mean(0),axis=1);msg.append(f'{t}: {len(q)} poses, radial RMS {np.sqrt(np.mean(e**2)):.3f} mm, max {max(e):.3f} mm')
        messagebox.showinfo('Factory repeatability','\n'.join(msg) or 'No seat captures')
    def solve(self):
        if self.busy or self.p is None:return
        names=[n for n,v in self.options.items() if v.get()];p,rows=copy.deepcopy(self.p),copy.deepcopy(self.rows);self.busy=True;self.set_output('Fitting geometry...')
        def run():
            try:self.events.put(('result',fit_model(p,rows,FACES,names)))
            except Exception as e:self.events.put(('fiterror',str(e)))
        threading.Thread(target=run,daemon=True).start()
    def set_output(self,text):self.out.configure(state='normal');self.out.delete('1.0','end');self.out.insert('end',text);self.out.configure(state='disabled')
    def show_report(self):
        r=self.report;head='IDENTIFIABLE CANDIDATE — NOT CERTIFIED' if r['candidate_identifiable'] else 'NOT IDENTIFIABLE / BOUND OR SOLVER FAILURE — DO NOT USE';self.set_output(head+'\n\n'+json.dumps(r,indent=2));self.nb.select(3)
    def demo(self):
        if self.busy or (self.worker and self.worker.is_alive()):return
        if self.rows and not messagebox.askyesno('Synthetic demo','Replace current session?'):return
        from demo import data
        self.reset();self.p,self.rows=data();self.info={'model':'SYNTHETIC','serial':'DEMO','firmware':'not hardware'};self.corrected=None;self.report=None;self.latest=None;self.status.config(text='SIMULATION ONLY');self.device.config(text='Synthetic seat data: injected +4 mm upper arm and +0.6° shoulder zero.');self.update_rows();self.arm_points=fk(np.asarray(self.rows[0]['q']),self.p,True)[0] if self.rows else None;self.redraw_arm();self.nb.select(1)
    def save(self):
        if self.p is None:return
        path=filedialog.asksaveasfilename(defaultextension='.json',filetypes=[('Session JSON','*.json')]);
        if path:Path(path).write_text(json.dumps(dict(factory=self.p,device=self.info,records=self.rows),indent=2))
    def load(self):
        if self.busy or (self.worker and self.worker.is_alive()):return
        path=filedialog.askopenfilename(filetypes=[('Session JSON','*.json')]);
        if not path:return
        try:
            x=json.loads(Path(path).read_text(encoding='utf-8'));p=x['factory'];rows=x['records'];fk(np.zeros((1,6)),p)
            for r in rows:
                assert len(r['q'])==6 and np.all(np.isfinite(r['q'])) and r['kind'] in ('seat','face') and r['set'] in ('fit','check') and (r['kind']!='face' or r['target'] in FACES)
            self.reset();self.p,self.info,self.rows=p,x['device'],rows;self.corrected=None;self.report=None;self.latest=None;self.status.config(text='OFFLINE SESSION');self.device.config(text=str(self.info));self.update_rows();self.arm_points=None;self.redraw_arm()
        except Exception as e:messagebox.showerror('Session',str(e))
    def export(self):
        if not self.report:return
        path=filedialog.asksaveasfilename(defaultextension='.json',filetypes=[('Candidate JSON','*.json')]);
        if path:Path(path).write_text(json.dumps(dict(device=self.info,factory=self.p,candidate=self.corrected,report=self.report,warning='Host-side candidate only. Do not use for inspection until independently validated.'),indent=2))
def packaged_self_test(report_path):
    """Exercise the frozen entry point, UI assets and solver without opening serial."""
    import traceback
    report = {'passed': False, 'frozen': bool(getattr(sys, 'frozen', False))}
    app = None
    try:
        from serial.tools.list_ports import comports
        from demo import data
        import serial
        # Import and enumerate only: no serial open and no device commands.
        report['serial_ports_detected'] = len(comports())
        app = App()
        app.update()
        if not getattr(app, 'pic', None) or app.pic.width() <= 0:
            raise RuntimeError('Fixture image did not load')
        if not (ROOT / 'Calibration cube.stl').is_file():
            raise RuntimeError('Original fixture STL was not bundled')
        if len(app.nb.tabs()) != 4:
            raise RuntimeError('Workspaces missing')
        app.p, app.rows = data()
        app.update_rows()
        for i in range(4):
            app.nb.select(i)
            app.update()
        app.toggle_nav()
        app.update()
        names = list(PARAMS)
        _, result = fit_model(app.p, app.rows, FACES, [names[0], names[2]])
        if not result['candidate_identifiable'] or abs(result['corrections'][names[0]]-4) > .001 or abs(result['corrections'][names[2]]-.6) > .001:
            raise RuntimeError('Synthetic calibration failed')
        report.update(passed=True, corrections=result['corrections'])
    except Exception:
        report['error'] = traceback.format_exc()
    finally:
        if app is not None:
            app.destroy()
        Path(report_path).write_text(json.dumps(report, indent=2), encoding='utf-8')
    return 0 if report['passed'] else 1

if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--self-test':
        sys.exit(packaged_self_test(sys.argv[2]))
    App().mainloop()

