package com.junliang.midibridge;

/** Choose once at arming time, never change the stroke protocol for held fingers. */
enum LiveMode {
 TAP("短点按"), COMPAT("兼容长按"), REUSE("复用长按");
 final String label;
 LiveMode(String label){this.label=label;}
 static LiveMode choose(boolean hold,boolean preferReuse,boolean verified){
  if(!hold)return TAP;
  return preferReuse&&verified?REUSE:COMPAT;
 }
}
