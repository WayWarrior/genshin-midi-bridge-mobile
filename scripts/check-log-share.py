#!/usr/bin/env python3
"""Exercise production provider snapshot/open/query/clear against small JVM doubles.
Requires build-manual.sh. This does not exercise OEM Chooser or Android URI grant enforcement."""
from pathlib import Path
import os, subprocess, tempfile
root=Path(__file__).resolve().parents[1]
app=root/"app/build/manual/classes"
sdk=Path(os.environ.get("ANDROID_SDK_ROOT",os.environ.get("ANDROID_HOME","")))/"platforms/android-35/android.jar"
assert app.exists() and sdk.exists()
stubs={
"android/content/Context":"""public class Context{public java.io.File dir;public java.io.File getCacheDir(){return dir;}}""",
"android/content/ContentProvider":"""public class ContentProvider{public static Context app=new Context();public Context getContext(){return app;}}""",
"android/net/Uri":"""public class Uri{
 public String authority,path;
 public String getAuthority(){return authority;}public String getEncodedPath(){return path;}
 public static class Builder{
  Uri u=new Uri();public Builder scheme(String s){if(!s.equals("content"))throw new AssertionError();return this;}
  public Builder authority(String a){u.authority=a;return this;}
  public Builder appendPath(String p){u.path="/"+p;return this;}public Uri build(){return u;}
 }
}""",
"android/database/Cursor":"""public interface Cursor{}""",
"android/database/MatrixCursor":"""public class MatrixCursor implements Cursor{
 public String[] columns;public Iterable<?> values;
 public MatrixCursor(String[] cols,int capacity){columns=cols;}
 public void addRow(Iterable<?> row){values=row;}
}""",
"android/os/ParcelFileDescriptor":"""public class ParcelFileDescriptor{
 public java.io.File file;
 public static ParcelFileDescriptor open(java.io.File f,int flags){
  if(flags!=0x10000000)throw new AssertionError("grant must be read-only");
  ParcelFileDescriptor p=new ParcelFileDescriptor();p.file=f;return p;
 }
}""",
"com/junliang/midibridge/ShareChecks":"""import android.content.*;import android.database.*;import android.net.*;
import java.io.*;import java.nio.file.Files;import java.nio.charset.StandardCharsets;
public class ShareChecks{
 static int checks;
 static void ok(boolean v){if(!v)throw new AssertionError("failed: "+checks);checks++;}
 static String read(LogProvider p,Uri u)throws Exception{return new String(Files.readAllBytes(p.openFile(u,"r").file.toPath()),StandardCharsets.UTF_8);}
 static void deny(LogProvider p,Uri u,String mode)throws Exception{
  try{p.openFile(u,mode);throw new AssertionError("unexpected read or write");}catch(FileNotFoundException expected){checks++;}
 }
 public static void main(String[] args)throws Exception{
  LogProvider p=new LogProvider();Context c=p.getContext();c.dir=new File(args[0]);
  String data="原琴 / 测试日志 / 收到起音 3 → 完成 3";
  Uri first=LogProvider.snapshot(c,data),second=LogProvider.snapshot(c,"新日志");
  ok(!first.getEncodedPath().equals(second.getEncodedPath()));ok(data.equals(read(p,first)));ok("新日志".equals(read(p,second)));
  MatrixCursor cursor=(MatrixCursor)p.query(first,null,null,null,null);
  ok(cursor.columns[0].equals("_display_name")&&cursor.columns[1].equals("_size"));
  java.util.Iterator<?> items=cursor.values.iterator();ok(items.next().toString().endsWith(".txt"));
  ok(items.next().equals((long)data.getBytes(StandardCharsets.UTF_8).length));
  deny(p,first,"w");deny(p,first,"rw");
  Uri arbitrary=new Uri.Builder().authority(first.getAuthority()).appendPath("bridge-current.txt").build();
  deny(p,arbitrary,"r");ok(p.query(arbitrary,null,null,null,null)==null);
  for(int i=0;i<8;i++)LogProvider.snapshot(c,"日志"+i);
  File[] files=new File(c.dir,"diagnostic-exports").listFiles();ok(files.length<=3);
  Uri latest=LogProvider.snapshot(c,"现存");ok(read(p,latest).equals("现存"));
  LogProvider.prune(c,true);deny(p,latest,"r");ok(new File(c.dir,"diagnostic-exports").listFiles().length==0);
  System.out.println("PASS "+checks+" read-only TXT share, metadata, isolation, retention and clearing assertions (JVM doubles)");
 }
}"""
}
with tempfile.TemporaryDirectory() as tmp:
 base=Path(tmp);sources=[]
 for name,body in stubs.items():
  f=base/(name+".java");f.parent.mkdir(exist_ok=True,parents=True)
  f.write_text("package "+name.rsplit("/",1)[0].replace("/",".")+";"+body)
  sources.append(str(f))
 cp=os.pathsep.join(map(str,[base,app,sdk]))
 subprocess.run(["java","com.sun.tools.javac.Main","-source","8","-target","8","-cp",cp,"-d",tmp,*sources],check=True)
 subprocess.run(["java","-cp",cp,"com.junliang.midibridge.ShareChecks",tmp],check=True)

