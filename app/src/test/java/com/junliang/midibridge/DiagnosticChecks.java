package com.junliang.midibridge;

import java.io.File;
import java.nio.file.Files;
import java.util.concurrent.*;
import static com.junliang.midibridge.BridgeLog.Count.*;

public final class DiagnosticChecks {
 private static int checks;
 private static void check(boolean ok,String why){checks++;if(!ok)throw new AssertionError(why);}
 private static String report(BridgeLog log)throws Exception{
  CompletableFuture<String> ready=new CompletableFuture<>();
  log.export("无障碍=true 映射=false",ready::complete);
  String text=ready.get(5,TimeUnit.SECONDS);
  check(text!=null,"read failed");return text;
 }
 public static void main(String[] args)throws Exception{run();}
 public static void run()throws Exception{
  checks=0;
  check(LiveMode.choose(true,true,false)==LiveMode.COMPAT,"defaults must arm without probe");
  check(LiveMode.choose(true,true,true)==LiveMode.REUSE,"verified device uses reuse");
  check(LiveMode.choose(true,false,true)==LiveMode.COMPAT,"user preference takes priority");
  check(LiveMode.choose(false,true,true)==LiveMode.TAP,"explicit tap wins");
  check(!BridgeLog.packageTag("com.secret.notes","abc").contains("secret"),"no foreground app exposure");
  check(BridgeLog.packageTag("com.secret.game","com.secret.game").equals("自定义目标"),"private binding");
  File dir=Files.createTempDirectory("midi-diag").toFile();
  try{
   BridgeLog log=new BridgeLog();log.start(dir,"test-android");
   log.refused("校准缺失或尺寸不符");log.count(OFF);log.stop("触碰悬浮球");
   String first=report(log);
   check(first.contains("未开启：校准缺失")&&first.contains("映射未开=1"),"arm failure survives menu");
   log.arm("兼容长按","设备测试");log.count(INPUT);log.count(MAPPED);log.count(ROUTED);
   log.count(SUBMITTED);log.count(CANCEL);log.issue("长按被取消");log.stop("暂停实时演奏");
   log.stop("触碰悬浮球");log.count(INPUT);log.count(OFF);
   String s=report(log);
   check(s.contains("收到起音 1 → 音高有效 1 → 进入触控 1 → 系统接收 1 → 系统完成 0"),"partial route retained");
   check(s.contains("取消 1")&&s.contains("长按被取消")&&s.contains("暂停实时演奏"),"callback and initial stop preserved");
   check(s.indexOf("校准缺失")<s.indexOf("设备测试"),"event order");
   BridgeLog next=new BridgeLog();next.start(dir,"after-restart");
   String reopened=report(next);
   check(reopened.contains("长按被取消")&&reopened.contains("after-restart"),"last session readable after restart");
   next.arm("短点按","start");
   ExecutorService exec=Executors.newFixedThreadPool(3);
   try{
    for(int i=0;i<3;i++)exec.submit(()->{for(int n=0;n<10000;n++){next.count(INPUT);next.count(MAPPED);}});
   }finally{exec.shutdown();check(exec.awaitTermination(5,TimeUnit.SECONDS),"counters should not wait for writer");}
   next.stop("结束");
   check(report(next).contains("收到起音 30000 → 音高有效 30000"),"thread-safe counts");
   StringBuilder data=new StringBuilder();for(int i=0;i<300;i++)data.append('测');
   for(int round=0;round<5;round++){
    for(int k=0;k<85;k++)next.event("轮"+round+" "+data);
    next.event("尾部"+round);
    String out=report(next);
    check(out.contains("尾部"+round)&&!out.contains("\ufffd"),"intact UTF8 and newest event");
    check(out.getBytes("UTF-8").length<=2*BridgeLog.MAX_FILE+8192,"report bounded");
   }
   String rotated=report(next);
   check(!rotated.contains("尾部0")&&rotated.contains("尾部4"),"oldest entries rotate");
   check(rotated.contains("收到起音 30000"),"summary survives verbose rotation");
   CompletableFuture<Boolean> clear=new CompletableFuture<>();
   next.event("清理前待写记录");
   next.clear(()->clear.complete(true),()->clear.complete(false));
   check(clear.get(5,TimeUnit.SECONDS),"clear");
   String cleared=report(next);check(!cleared.contains("待写记录")&&!cleared.contains("尾部")&&cleared.contains("暂无记录"),"clear pending, current, previous and summary");
   next.event("恢复记录");check(report(next).contains("恢复记录"),"logging continues after clearing");
   System.out.println("PASS: "+checks+" diagnostic mode, persistence, rotation, redaction and export checks");
  }finally{for(File f:dir.listFiles())f.delete();dir.delete();}
 }
}
