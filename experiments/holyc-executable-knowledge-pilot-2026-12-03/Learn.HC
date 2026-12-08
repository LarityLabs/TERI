// TERI-owned bounded program-synthesis pilot. Runs under Aiwnios only.
I64 xa[4]={-2,0,1,4};
I64 ya[4]={-1,3,5,11};
I64 xb[3]={0,2,5};
I64 yb[3]={-1,1,4};

I64 ApplyOps(I64 x,I64 op0,I64 arg0,I64 op1,I64 arg1,I64 op_count)
{
  I64 y=x;
  if(op_count>0) {
    if(op0==1) y+=arg0;
    if(op0==2) y*=arg0;
  }
  if(op_count>1) {
    if(op1==1) y+=arg1;
    if(op1==2) y*=arg1;
  }
  return y;
}

I64 Fits(I64 key,I64 op0,I64 arg0,I64 op1,I64 arg1,I64 op_count)
{
  I64 i,n,x,y;
  if(key==101) {
    n=4;
    for(i=0;i<n;i++) {
      x=xa[i]; y=ya[i];
      if(ApplyOps(x,op0,arg0,op1,arg1,op_count)!=y) return 0;
    }
    return 1;
  }
  n=3;
  for(i=0;i<n;i++) {
    x=xb[i]; y=yb[i];
    if(ApplyOps(x,op0,arg0,op1,arg1,op_count)!=y) return 0;
  }
  return 1;
}

I64 record_keys[2]={0,0};
I64 record_op0[2]={0,0};
I64 record_arg0[2]={0,0};
I64 record_op1[2]={0,0};
I64 record_arg1[2]={0,0};
I64 record_op_count[2]={0,0};
I64 record_candidates[2]={0,0};
I64 task,key,op0,arg0,op1,arg1,task_index,identity0,identity1;

for(task_index=0;task_index<2;task_index++) {
  if(task_index==0) key=101; else key=202;
  for(op0=1;op0<=2;op0++) {
    for(arg0=-3;arg0<=3;arg0++) {
      identity0=(op0==1 && arg0==0) || (op0==2 && arg0==1);
      if(!identity0 && Fits(key,op0,arg0,0,0,1)) {
        record_candidates[task_index]++;
        if(record_candidates[task_index]==1) {
          record_keys[task_index]=key;
          record_op0[task_index]=op0; record_arg0[task_index]=arg0;
          record_op1[task_index]=0; record_arg1[task_index]=0;
          record_op_count[task_index]=1;
        }
      }
      for(op1=1;op1<=2;op1++) {
        if(op1!=op0 && !identity0) {
          for(arg1=-3;arg1<=3;arg1++) {
            identity1=(op1==1 && arg1==0) || (op1==2 && arg1==1);
            if(!identity1 && Fits(key,op0,arg0,op1,arg1,2)) {
              record_candidates[task_index]++;
              if(record_candidates[task_index]==1) {
                record_keys[task_index]=key;
                record_op0[task_index]=op0; record_arg0[task_index]=arg0;
                record_op1[task_index]=op1; record_arg1[task_index]=arg1;
                record_op_count[task_index]=2;
              }
            }
          }
        }
      }
    }
  }
  "TERI_SEARCH key=%d matching_programs=%d\n",key,record_candidates[task_index];
}

"TERI_LEARNED key=%d op_count=%d op0=%d arg0=%d op1=%d arg1=%d matching_programs=%d\n",record_keys[0],record_op_count[0],record_op0[0],record_arg0[0],record_op1[0],record_arg1[0],record_candidates[0];
"TERI_LEARNED key=%d op_count=%d op0=%d arg0=%d op1=%d arg1=%d matching_programs=%d\n",record_keys[1],record_op_count[1],record_op0[1],record_arg0[1],record_op1[1],record_arg1[1],record_candidates[1];
"TERI_LEARNER_COMPLETE records=%d\n",(record_keys[0]!=0)+(record_keys[1]!=0);
Exit;
