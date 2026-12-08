// Generated from records emitted by Learn.HC, then compiled in a fresh Aiwnios process.
I64 record_keys[2]={101,202};
I64 record_counts[2]={2,1};
I64 record_op0[2]={2,1};
I64 record_arg0[2]={2,-1};
I64 record_op1[2]={1,0};
I64 record_arg1[2]={3,0};

I64 FindRecord(I64 key)
{
  I64 i;
  for(i=0;i<2;i++) if(record_keys[i]==key) return i;
  return -1;
}
I64 FindWithout101(I64 key)
{
  if(key==record_keys[1]) return 1;
  return -1;
}
I64 FindWithout202(I64 key)
{
  if(key==record_keys[0]) return 0;
  return -1;
}
I64 ExecuteRecord(I64 index,I64 value)
{
  I64 result=value;
  if(index<0) return -2147483647;
  if(record_counts[index]>0) {
    if(record_op0[index]==1) result+=record_arg0[index];
    if(record_op0[index]==2) result*=record_arg0[index];
  }
  if(record_counts[index]>1) {
    if(record_op1[index]==1) result+=record_arg1[index];
    if(record_op1[index]==2) result*=record_arg1[index];
  }
  return result;
}

I64 test_a[3][2]={{-5,-7},{2,7},{7,17}};
I64 test_b[3][2]={{6,5},{-4,-5},{0,-1}};
I64 i,idx_a,idx_b,ok_a,ok_b,without_a,without_b,retain_b,retain_a,unknown;
I64 ya0,ya1,ya2,yb0,yb1,yb2;
idx_a=FindRecord(101); idx_b=FindRecord(202);
ya0=ExecuteRecord(idx_a,test_a[0][0]); ya1=ExecuteRecord(idx_a,test_a[1][0]); ya2=ExecuteRecord(idx_a,test_a[2][0]);
yb0=ExecuteRecord(idx_b,test_b[0][0]); yb1=ExecuteRecord(idx_b,test_b[1][0]); yb2=ExecuteRecord(idx_b,test_b[2][0]);
ok_a=(ya0==test_a[0][1]) && (ya1==test_a[1][1]) && (ya2==test_a[2][1]);
ok_b=(yb0==test_b[0][1]) && (yb1==test_b[1][1]) && (yb2==test_b[2][1]);
without_a=FindWithout101(101)<0; retain_b=FindWithout101(202)>=0;
without_b=FindWithout202(202)<0; retain_a=FindWithout202(101)>=0;
unknown=FindRecord(999)<0;
"TERI_COLD key=101 values=%d,%d,%d\n",ya0,ya1,ya2;
"TERI_COLD key=202 values=%d,%d,%d\n",yb0,yb1,yb2;
"TERI_COLD_CHECKS heldout101=%d heldout202=%d ablate101=%d retain202=%d ablate202=%d retain101=%d reject_unknown=%d\n",ok_a,ok_b,without_a,retain_b,without_b,retain_a,unknown;
Exit;
