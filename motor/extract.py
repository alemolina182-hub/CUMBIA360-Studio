import ctypes as c, pathlib,sys
import ctypes.util, os
l=c.CDLL(os.environ.get('C360_LIBARCHIVE') or ctypes.util.find_library('archive') or 'archive.dll'); P=c.c_void_p
for n,args,r in [('archive_read_new',[],P),('archive_read_support_filter_all',[P],c.c_int),('archive_read_support_format_all',[P],c.c_int),('archive_read_open_filename',[P,c.c_char_p,c.c_size_t],c.c_int),('archive_read_next_header',[P,c.POINTER(P)],c.c_int),('archive_entry_pathname',[P],c.c_char_p),('archive_read_data',[P,P,c.c_size_t],c.c_ssize_t),('archive_read_free',[P],c.c_int)]:
 f=getattr(l,n);f.argtypes=args;f.restype=r
out=pathlib.Path(sys.argv[2]);out.mkdir(exist_ok=True,parents=True);a=l.archive_read_new();l.archive_read_support_filter_all(a);l.archive_read_support_format_all(a);assert l.archive_read_open_filename(a,sys.argv[1].encode(),10240)==0
entry=P();buf=c.create_string_buffer(65536);count=0
while (status:=l.archive_read_next_header(a,c.byref(entry)))==0:
 name=pathlib.Path(l.archive_entry_pathname(entry).decode()).name
 if not name.lower().endswith('.ncw'):continue
 with (out/name).open('wb') as f:
  while (n:=l.archive_read_data(a,buf,len(buf)))>0:f.write(buf.raw[:n])
  if n<0:raise RuntimeError(name)
 count+=1
l.archive_read_free(a);print(count,status)
