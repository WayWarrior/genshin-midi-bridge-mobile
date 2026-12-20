package com.junliang.midibridge;

import android.content.*;
import android.database.Cursor;
import android.database.MatrixCursor;
import android.net.Uri;
import android.os.ParcelFileDescriptor;
import android.provider.OpenableColumns;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;

/** Only the generated, immutable TXT snapshots are shareable, never the rolling logs. */
public final class LogProvider extends ContentProvider {
 static final String AUTHORITY="com.junliang.midibridge.diagnostics";
 private static final String TYPE="text/plain";
 private static final String[] COLUMNS={OpenableColumns.DISPLAY_NAME,OpenableColumns.SIZE};
 private static File directory(Context c){return new File(c.getCacheDir(),"diagnostic-exports");}
 private static File target(Context c,Uri uri)throws FileNotFoundException{
  String path=uri.getEncodedPath();
  if(!AUTHORITY.equals(uri.getAuthority())||path==null||!path.matches("/GenshinMidi_[a-f0-9]{32}\\.txt"))
   throw new FileNotFoundException();
  File f=new File(directory(c),path.substring(1));
  if(!f.isFile())throw new FileNotFoundException();
  return f;
 }
 static void prune(Context c,boolean all)throws IOException{
  File dir=directory(c);
  if(!dir.exists())return;
  File[] files=dir.listFiles();
  if(files==null)throw new IOException();
  Arrays.sort(files,(a,b)->Long.compare(b.lastModified(),a.lastModified()));
  for(int i=0;i<files.length;i++){
   File file=files[i];
   if(all||i>=2||System.currentTimeMillis()-file.lastModified()>86400000L){
    if(!file.delete()&&file.exists())throw new IOException();
   }
  }
 }
 static Uri snapshot(Context c,String body)throws IOException{
  File dir=directory(c);
  if(!dir.isDirectory()&&!dir.mkdirs())throw new IOException();
  prune(c,false);
  File f=new File(dir,"GenshinMidi_"+UUID.randomUUID().toString().replace("-","")+".txt");
  try(FileOutputStream out=new FileOutputStream(f)){out.write(body.getBytes(StandardCharsets.UTF_8));}
  return new Uri.Builder().scheme("content").authority(AUTHORITY).appendPath(f.getName()).build();
 }
 @Override public boolean onCreate(){return true;}
 @Override public String getType(Uri uri){return TYPE;}
 @Override public ParcelFileDescriptor openFile(Uri uri,String mode)throws FileNotFoundException{
  if(!"r".equals(mode))throw new FileNotFoundException();
  return ParcelFileDescriptor.open(target(getContext(),uri),ParcelFileDescriptor.MODE_READ_ONLY);
 }
 @Override public Cursor query(Uri uri,String[] projection,String selection,String[] args,String order){
  File f;try{f=target(getContext(),uri);}catch(FileNotFoundException invalid){return null;}
  ArrayList<String> names=new ArrayList<>();ArrayList<Object> values=new ArrayList<>();
  for(String column:projection==null?COLUMNS:projection){
   if(OpenableColumns.DISPLAY_NAME.equals(column)){names.add(column);values.add(f.getName());}
   if(OpenableColumns.SIZE.equals(column)){names.add(column);values.add(f.length());}
  }
  MatrixCursor c=new MatrixCursor(names.toArray(new String[0]),1);c.addRow(values);return c;
 }
 @Override public Uri insert(Uri u,ContentValues v){throw new UnsupportedOperationException();}
 @Override public int update(Uri u,ContentValues v,String s,String[] a){throw new UnsupportedOperationException();}
 @Override public int delete(Uri u,String s,String[] a){throw new UnsupportedOperationException();}
}
