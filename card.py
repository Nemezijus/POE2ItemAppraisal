import tkinter as tk
from tkinter import font
import re
from profiles import BASES
import rolls
import evidence
from popup import fleeting

GOLD='#efc980'
BLUE='#91c6ff'
VIOLET='#c0afff'
DIM='#a4b2c4'
INK='#11161e'
PANEL='#1b2430'
TEXT='#f2f1e9'
MINT='#75ddba'

class Card(tk.Canvas):
    def __init__(self,parent):
        super().__init__(parent,bg=INK,highlightthickness=0,height=100,width=100)
        self.fonts={}
        self.result=None
        self.hitboxes=[]
        self.details={}
        self.bind('<Button-1>',self.inspect)
        self.bind('<Motion>',lambda e:self.configure(cursor='hand2' if self.at(e) else ''))
        self.bind('<Button-3>',self.open_pool)
        self.bind('<Configure>',lambda e:self.draw())
        self.bind('<MouseWheel>',lambda e:self.yview_scroll(-int(e.delta/120)*3,'units'))
        self.configure(yscrollincrement=16)

    def at(self,event):
        x,y=self.canvasx(event.x),self.canvasy(event.y)
        return next((self.details[b] for b in self.find_overlapping(x,y,x,y) if b in self.details),None)

    def inspect(self,event):
        info=self.at(event)
        if not info:
            return
        m,role,reason=info
        win=tk.Toplevel(self,bg=INK)
        win.transient(self.winfo_toplevel())
        win.title('Touchstone   /   Roll details')
        body=tk.Text(win,bg=PANEL,fg=TEXT,width=45,height=12,padx=18,pady=14,wrap='word',font=('Segoe UI',11),relief='flat')
        body.pack(fill='both',expand=True)
        body.tag_config('head',foreground=evidence.COLORS[role],font=('Segoe UI',14,'bold'))
        body.insert('end',role+'    /    '+m.side+'    T'+str(m.tier or '?')+'\n\n','head')
        body.insert('end',reason+'\n\n'+m.raw+'\n\nSource  ·  '+m.source)
        body.configure(state='disabled')
        return fleeting(win,body)

    def open_pool(self,event):
        x,y=self.canvasx(event.x),self.canvasy(event.y)
        for box,side in self.hitboxes:
            left,top,right,bottom=self.coords(box)
            if left<=x<=right and top<=y<=bottom:
                return rolls.window(self,self.result,side)

    def put(self,x,y,text,c=TEXT,size=13,width=0,bold=False,center=False):
        key=(size,bold)
        if key not in self.fonts:
            self.fonts[key]=font.Font(family='Segoe UI',size=-size,weight='bold' if bold else 'normal')
        obj=self.create_text(x,y,text=text,fill=c,font=self.fonts[key],width=width,
                             anchor='n' if center else 'nw',justify='center' if center else 'left')
        return self.bbox(obj)[3]+1

    def panel(self,x,y,w,h,fill=PANEL,border=''):
        obj=self.create_rectangle(x,y,x+w,y+h,fill=fill,outline=border)
        self.tag_lower(obj)
        return obj

    def show(self,r):
        self.result=r
        self.draw()
        self.yview_moveto(0)

    def draw(self):
        r=self.result
        if not r:
            return
        self.delete('all')
        self.hitboxes.clear()
        self.details.clear()
        roles={id(m):info for m,info in zip(r.mods,evidence.roles(r))}
        available=self.winfo_width()
        w=min(496,max(320,available-36))
        middle=w//2
        tint=GOLD if r.rarity=='Rare' else VIOLET if r.rarity=='Magic' else TEXT
        y=self.put(middle,16,r.name or r.base,tint,19,w-28,True,True)
        identity=r.base if r.name!=r.base else r.cls
        y=self.put(middle,y+4,f'{identity}    /    {r.rarity}    /    iLvl {r.level or "?"}',DIM,13,w-24,False,True)
        if r.states:
            y=self.put(middle,y+5,'    ·    '.join(r.states).upper(),GOLD,12,w-32,True,True)

        self.panel(0,6,w,y+8,'#171f29','#37404d')
        y+=25
        unsure=[m for m in r.mods if not m.side]
        can_count=r.parsed and not unsure and all(sum(m.side==s for m in r.mods)<=r.limit for s in ('Prefix','Suffix'))
        if r.limit:
            cw=(w-12)//2
            cols=[]
            for x,side,color in [(0,'Prefix',BLUE),(cw+12,'Suffix',VIOLET)]:
                mods=[m for m in r.mods if m.side==side]
                cols.append((x,side,color,mods))
                self.put(x+8,y,side.upper()+'ES    '+(str(len(mods))+' / '+str(r.limit) if can_count else '?'),color,13,cw-16,True)
                self.create_line(x,y+22,x+cw,y+22,fill=color)
            y+=30
            capacity=2 if r.profile=='Passive' else 1 if r.profile=='Recovery' else 3
            rows=max([r.limit,capacity]+[len(c[3]) for c in cols])
            height=66
            # Measure wrapped titles and values before placing a uniform grid.
            entries={}
            for x,side,color,mods in cols:
                for i,m in enumerate(mods):
                    role,reason=roles[id(m)]
                    accent=evidence.COLORS[role]
                    start=set(self.find_all())
                    self.put(x+12,8,'T'+str(m.tier or '?'),TEXT,15,37,True)
                    v=self.put(x+49,9,role.upper(),accent,12,cw-56,True)
                    v=self.put(x+12,v+4,evidence.value(m),TEXT,14,cw-22)
                    badges=list(m.states)
                    if m.source!='game':
                        badges.append('Estimated' if m.source=='range' else m.source)
                    if badges:
                        v=self.put(x+12,v+3,' · '.join(badges),GOLD,12,cw-22,True)
                    height=max(height,v+10)
                    entries[x,i]=set(self.find_all())-start
            self.slot_height=height
            for i in range(rows):
                for x,side,color,mods in cols:
                    if i<len(mods):
                        for obj in entries[x,i]:
                            self.move(obj,0,y)
                        fill='#1b2a3c' if x==0 else '#26253c'
                    else:
                        locked=i>=r.limit
                        msg=('Rare only' if locked else 'Slot uncertain' if not can_count else
                             'Empty '+side.lower() if r.restricted else '+   Open '+side.lower())
                        self.put(x+cw//2,y+height//2-10,msg,'#8997a9' if locked else DIM,13,cw-16,False,True)
                        fill='#121923' if locked else '#171f29'
                    box=self.panel(x,y,cw,height,fill,'#303c4d')
                    self.hitboxes.append((box,side))
                    if i<len(mods):
                        m=mods[i]
                        role,reason=roles[id(m)]
                        self.details[box]=(m,role,reason)
                        self.create_line(x+2,y+5,x+2,y+height-5,fill=evidence.COLORS[role],width=3)
                y+=height+8
        if unsure:
            y=self.put(middle,y+6,'UNASSIGNED   /   Copy with advanced descriptions',GOLD,12,w-20,True,True)
            for m in unsure:
                y=self.put(middle,y,'T'+str(m.tier or '?')+'   '+m.raw,TEXT,14,w-20,False,True)
        if r.limit:
            y=self.put(middle,y+4,'Click a roll for details    ·    Right-click a slot for possible rolls',DIM,12,w-20,False,True)+8
        def group(title,lines,color=TEXT):
            nonlocal y
            if not lines:
                return
            y+=13
            self.create_line(32,y,middle-80,y,fill='#445062')
            self.create_line(middle+80,y,w-32,y,fill='#445062')
            y=self.put(middle,y-7,title,GOLD,11,w-32,True,True)+3
            for line in lines:
                y=self.put(middle,y,line,color,14,w-56,False,True)+1

        stats,req,sockets=[],[],[]
        for line in r.core:
            if line.startswith(('Requires','Requirements','Level:','Str:','Dex:','Int:')):
                req.append(line.removeprefix('Requires: ').removeprefix('Requirements: ').strip())
            elif line.startswith('Sockets:'):
                sockets.append(line)
            else:
                stats.append(line)
        group('PROPERTIES',stats)
        group('REQUIREMENTS',[x for x in req if x!='Requirements:'])
        group('SOCKETS',sockets,BLUE)
        effects={}
        for raw in r.extras:
            key='IMPLICIT' if re.search(r'implicit',raw,re.I) else 'ENHANCEMENT' if re.search(r'enhance|enchant|allocates',raw,re.I) else 'AUGMENTS'
            effects.setdefault(key,[]).append(re.sub(r'^\{[^}]*\}\n?','',raw))
        for key,lines in effects.items():
            group(key,lines,BLUE)
        if r.restricted:
            group('RESTRICTIONS',rolls.restrictions(r),GOLD)
        for t in r.info:
            if t.startswith('Missing'):
                y=self.put(middle,y+4,t,DIM,13,w-20,False,True)
        y=self.put(middle,y+10,'Filter '+BASES['version']+'    ·    T? = unverified or untiered',DIM,12,w-20,False,True)
        self.move('all',max(0,(available-w)//2),0)
        self.configure(scrollregion=(0,0,available,y+18))
