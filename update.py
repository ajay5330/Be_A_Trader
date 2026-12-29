import glob,csv,base64,array,calendar,time,gzip,json,re,subprocess,tempfile
ts=lambda x:calendar.timegm(time.strptime(x,'%Y-%m-%dT%H:%M:%S'))
def read(p):
    for f in sorted(glob.glob(p)):
        for r in csv.DictReader(open(f)):
            yield [ts(r['Timestamp'][:19])]+[round(float(r[k])*100) for k in ('Open','High','Low','Close')]
def pack(name):
    d=tempfile.mkdtemp()
    subprocess.run(['git','clone','-q','--depth','1',f'https://github.com/technovusin/{name}-historical-data.git',d],check=True)
    year=max(glob.glob(d+'/1min/2*'))[-4:]
    cur=ts(year+'-01-01T00:00:00');day={}
    for r in read(d+'/1min/*/*.csv'):
        if r[0]>=cur: continue
        k=r[0]//86400*86400+33300;z=day.get(k)
        if not z: day[k]=[k,*r[1:],22500]
        else: z[2]=max(z[2],r[2]);z[3]=min(z[3],r[3]);z[4]=r[4]
    fine=[r+[15] for r in read(f'{d}/15sec/{year}/*.csv')]
    cut=fine[0][0]//86400*86400 if fine else 10**12
    rows=[day[k] for k in sorted(day)]+[r+[60] for r in read(f'{d}/1min/{year}/*.csv') if r[0]<cut]+fine
    assert len(rows)>1000 and all(a[0]<b[0] for a,b in zip(rows,rows[1:])),name+': bad data'
    out=array.array('i');t=c=0
    for q,o,h,l,cl,du in rows:
        out.extend([q-t,o-c,h-o,l-o,cl-o,du]);t,c=q,cl
    print(name,'up to',time.strftime('%F %T',time.gmtime(t)))
    return base64.b64encode(gzip.compress(out.tobytes(),9,mtime=0)).decode()
data=json.dumps({'NIFTY 50':pack('nifty50'),'BANK NIFTY':pack('banknifty'),'SENSEX':pack('sensex')})
page=open('index.html',encoding='utf-8').read()
page,n=re.subn(r'DATA=\{[^}]*\};',lambda m:'DATA='+data+';',page,count=1)
assert n==1,'DATA block not found in index.html'
open('index.html','w',encoding='utf-8').write(page)
