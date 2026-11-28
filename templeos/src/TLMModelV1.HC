// TERI Model v1 reader and one-layer last-position inference kernel.
// Include TLMSha256.HC before this file.

I64 TLMV1HeaderBytes=80;
I64 TLMV1MaxVocab=1024;
I64 TLMV1MaxEmbed=512;
I64 TLMV1MaxContext=256;
I64 TLMV1MaxFF=2048;
I64 TLMV1MaxParameters=50000000;

I64 TLMModelError=0;
I64 TLMVocab=0,TLMEmbed=0,TLMContext=0,TLMFF=0;
I64 TLMDType=0,TLMArchitecture=0,TLMTokenizer=0;
I64 TLMParameterCount=0,TLMPayloadBytes=0;
F64 *TLMModelWeights=NULL;
I64 TLMOffE=0,TLMOffPos=0,TLMOffQ=0,TLMOffK=0,TLMOffV=0,TLMOffO=0;
I64 TLMOffF=0,TLMOffFB=0,TLMOffG=0,TLMOffGB=0,TLMOffOut=0,TLMOffOutB=0;

U32 TLMModelU32LE(U8 *p,I64 off)
{
  U32 x;
  x=(U32)p[off]|((U32)p[off+1]<<8)|((U32)p[off+2]<<16)|((U32)p[off+3]<<24);
  return x&0xFFFFFFFF;
}

U64 TLMModelU64LE(U8 *p,I64 off)
{
  U64 lo,hi;
  lo=TLMModelU32LE(p,off);
  hi=TLMModelU32LE(p,off+4);
  return lo|(hi<<32);
}

U0 TLMFloat32LEToFloat64(U8 *p,I64 off,F64 *out,I64 *valid)
{
  U32 bits,exponent,fraction,sign;
  I64 shift,i;
  F64 value;
  bits=TLMModelU32LE(p,off);
  sign=bits>>31;
  exponent=(bits>>23)&0xFF;
  fraction=bits&0x7FFFFF;
  if(exponent==0xFF) { *valid=0; *out=0; return; }
  if(exponent==0) {
    value=fraction;
    for(i=0;i<149;i++) value/=2.0;
  } else {
    value=1.0+fraction/8388608.0;
    shift=exponent-127;
    if(shift>0) for(i=0;i<shift;i++) value*=2.0;
    if(shift<0) for(i=0;i<-shift;i++) value/=2.0;
  }
  if(sign) value=-value;
  *out=value;
  *valid=1;
}

I64 TLMModelReject(U8 *file,I64 error)
{
  if(file) Free(file);
  TLMModelError=error;
  return 0;
}

U0 TLMModelFree()
{
  if(TLMModelWeights) Free(TLMModelWeights);
  TLMModelWeights=NULL;
  TLMVocab=0; TLMEmbed=0; TLMContext=0; TLMFF=0;
  TLMDType=0; TLMArchitecture=0; TLMTokenizer=0;
  TLMParameterCount=0; TLMPayloadBytes=0; TLMModelError=0;
}

I64 TLMFiniteValue(F64 value)
{
  return value==value&&value<=1e300&&value>=-1e300;
}

U0 TLMForwardFreeBuffers(F64 *x,F64 *q,F64 *k,F64 *v,F64 *weights,
                         F64 *context_vec,F64 *hidden,F64 *ff_vec)
{
  if(x) Free(x); if(q) Free(q); if(k) Free(k); if(v) Free(v);
  if(weights) Free(weights); if(context_vec) Free(context_vec);
  if(hidden) Free(hidden); if(ff_vec) Free(ff_vec);
}

I64 TLMModelLoadV1(U8 *path)
{
  I64 file_size,i,dtype_bytes,dtype,payload_len,parameter_len,valid;
  U8 *file;
  U8 digest[32];
  U32 vocab,embed,context,ff;
  U64 parameter_count,payload_bytes,expected_parameters,expected_bytes;
  F64 *weights;
  U8 *payload;
  if(TLMModelWeights) TLMModelFree();
  TLMModelError=0;
  file=FileRead(path,&file_size);
  if(!file) return TLMModelReject(NULL,1);
  if(file_size<TLMV1HeaderBytes) return TLMModelReject(file,2);
  if(file[0]!=0x54||file[1]!=0x45||file[2]!=0x52||file[3]!=0x49||
     file[4]!=0x0D||file[5]!=0x0A||file[6]!=0x1A||file[7]!=0x0A)
    return TLMModelReject(file,3);
  if((TLMModelU32LE(file,8)&0xFFFF)!=1) return TLMModelReject(file,4);
  if((TLMModelU32LE(file,10)&0xFFFF)!=TLMV1HeaderBytes)
    return TLMModelReject(file,5);
  if(file[13]!=1) return TLMModelReject(file,17);
  if(file[14]>1) return TLMModelReject(file,18);
  if(file[15]) return TLMModelReject(file,6);
  dtype=file[12];
  dtype_bytes=0;
  if(dtype==1) dtype_bytes=4;
  if(dtype==2) dtype_bytes=8;
  if(!dtype_bytes) return TLMModelReject(file,7);
  vocab=TLMModelU32LE(file,16);
  embed=TLMModelU32LE(file,20);
  context=TLMModelU32LE(file,24);
  ff=TLMModelU32LE(file,28);
  if(!vocab||vocab>TLMV1MaxVocab||!embed||embed>TLMV1MaxEmbed||
     !context||context>TLMV1MaxContext||!ff||ff>TLMV1MaxFF)
    return TLMModelReject(file,8);
  if(file[14]==1&&vocab!=128) return TLMModelReject(file,18);
  expected_parameters=2*vocab*embed+context*embed+
      4*embed*embed+2*embed*ff+ff+embed+vocab;
  if(expected_parameters>TLMV1MaxParameters)
    return TLMModelReject(file,9);
  parameter_count=TLMModelU64LE(file,32);
  payload_bytes=TLMModelU64LE(file,40);
  expected_bytes=expected_parameters*dtype_bytes;
  if(parameter_count!=expected_parameters||payload_bytes!=expected_bytes)
    return TLMModelReject(file,10);
  if(payload_bytes>file_size||payload_bytes+TLMV1HeaderBytes!=file_size)
    return TLMModelReject(file,11);
  payload_len=payload_bytes;
  parameter_len=parameter_count;
  payload=file+TLMV1HeaderBytes;
  TLMSha256(payload,payload_len,digest);
  for(i=0;i<32;i++) if(digest[i]!=file[48+i])
    return TLMModelReject(file,12);
  weights=MAlloc(parameter_len*sizeof(F64));
  if(!weights) return TLMModelReject(file,13);
  for(i=0;i<parameter_len;i++) {
    if(dtype_bytes==4) {
      TLMFloat32LEToFloat64(payload,i*4,&weights[i],&valid);
      if(!valid) { Free(weights); return TLMModelReject(file,14); }
    } else {
      MemCpy(&weights[i],payload+i*8,8);
    }
    if(weights[i]!=weights[i]||weights[i]>1e100||weights[i]<-1e100) {
      Free(weights);
      return TLMModelReject(file,14);
    }
  }
  TLMArchitecture=file[13]; TLMTokenizer=file[14];
  Free(file);
  TLMVocab=vocab; TLMEmbed=embed; TLMContext=context; TLMFF=ff;
  TLMDType=dtype;
  TLMParameterCount=parameter_len;
  TLMPayloadBytes=payload_len;
  TLMModelWeights=weights;
  TLMOffE=0;
  TLMOffPos=TLMOffE+TLMVocab*TLMEmbed;
  TLMOffQ=TLMOffPos+TLMContext*TLMEmbed;
  TLMOffK=TLMOffQ+TLMEmbed*TLMEmbed;
  TLMOffV=TLMOffK+TLMEmbed*TLMEmbed;
  TLMOffO=TLMOffV+TLMEmbed*TLMEmbed;
  TLMOffF=TLMOffO+TLMEmbed*TLMEmbed;
  TLMOffFB=TLMOffF+TLMFF*TLMEmbed;
  TLMOffG=TLMOffFB+TLMFF;
  TLMOffGB=TLMOffG+TLMEmbed*TLMFF;
  TLMOffOut=TLMOffGB+TLMEmbed;
  TLMOffOutB=TLMOffOut+TLMVocab*TLMEmbed;
  return 1;
}

I64 TLMForwardLast(I64 *tokens,I64 count,F64 *logits)
{
  I64 p,d,i,j,best;
  F64 scale,max_score,sum,value,score;
  F64 *x,*q,*k,*v,*weights,*context_vec,*hidden,*ff_vec;
  if(!TLMModelWeights||count<1||count>TLMContext) return 0;
  for(p=0;p<count;p++) if(tokens[p]<0||tokens[p]>=TLMVocab) return 0;
  x=MAlloc(count*TLMEmbed*sizeof(F64));
  q=MAlloc(TLMEmbed*sizeof(F64));
  k=MAlloc(count*TLMEmbed*sizeof(F64));
  v=MAlloc(count*TLMEmbed*sizeof(F64));
  weights=MAlloc(count*sizeof(F64));
  context_vec=MAlloc(TLMEmbed*sizeof(F64));
  hidden=MAlloc(TLMEmbed*sizeof(F64));
  ff_vec=MAlloc(TLMFF*sizeof(F64));
  if(!x||!q||!k||!v||!weights||!context_vec||!hidden||!ff_vec) {
    if(x) Free(x); if(q) Free(q); if(k) Free(k); if(v) Free(v);
    if(weights) Free(weights); if(context_vec) Free(context_vec);
    if(hidden) Free(hidden); if(ff_vec) Free(ff_vec);
    return 0;
  }
  for(p=0;p<count;p++) for(d=0;d<TLMEmbed;d++)
    x[p*TLMEmbed+d]=TLMModelWeights[TLMOffE+tokens[p]*TLMEmbed+d]+
                    TLMModelWeights[TLMOffPos+p*TLMEmbed+d];
  p=count-1;
  for(d=0;d<TLMEmbed;d++) {
    value=0;
    for(i=0;i<TLMEmbed;i++)
      value+=x[p*TLMEmbed+i]*TLMModelWeights[TLMOffQ+d*TLMEmbed+i];
    if(!TLMFiniteValue(value)) {
      TLMForwardFreeBuffers(x,q,k,v,weights,context_vec,hidden,ff_vec);
      return 0;
    }
    q[d]=value;
  }
  for(j=0;j<count;j++) for(d=0;d<TLMEmbed;d++) {
    value=0;
    for(i=0;i<TLMEmbed;i++) {
      value+=x[j*TLMEmbed+i]*TLMModelWeights[TLMOffK+d*TLMEmbed+i];
    }
    if(!TLMFiniteValue(value)) {
      TLMForwardFreeBuffers(x,q,k,v,weights,context_vec,hidden,ff_vec);
      return 0;
    }
    k[j*TLMEmbed+d]=value;
    value=0;
    for(i=0;i<TLMEmbed;i++)
      value+=x[j*TLMEmbed+i]*TLMModelWeights[TLMOffV+d*TLMEmbed+i];
    if(!TLMFiniteValue(value)) {
      TLMForwardFreeBuffers(x,q,k,v,weights,context_vec,hidden,ff_vec);
      return 0;
    }
    v[j*TLMEmbed+d]=value;
  }
  scale=1.0/Sqrt(TLMEmbed);
  max_score=-1e300;
  for(j=0;j<count;j++) {
    score=0;
    for(d=0;d<TLMEmbed;d++) score+=q[d]*k[j*TLMEmbed+d];
    if(!TLMFiniteValue(score)) {
      TLMForwardFreeBuffers(x,q,k,v,weights,context_vec,hidden,ff_vec);
      return 0;
    }
    weights[j]=score*scale;
    if(!TLMFiniteValue(weights[j])) {
      TLMForwardFreeBuffers(x,q,k,v,weights,context_vec,hidden,ff_vec);
      return 0;
    }
    if(weights[j]>max_score) max_score=weights[j];
  }
  sum=0;
  for(j=0;j<count;j++) { weights[j]=Exp(weights[j]-max_score); sum+=weights[j]; }
  if(sum<=0||!TLMFiniteValue(sum)) {
    TLMForwardFreeBuffers(x,q,k,v,weights,context_vec,hidden,ff_vec);
    return 0;
  }
  for(j=0;j<count;j++) weights[j]/=sum;
  for(d=0;d<TLMEmbed;d++) {
    context_vec[d]=0;
    for(j=0;j<count;j++) context_vec[d]+=weights[j]*v[j*TLMEmbed+d];
  }
  for(d=0;d<TLMEmbed;d++) {
    value=x[p*TLMEmbed+d];
    for(i=0;i<TLMEmbed;i++)
      value+=context_vec[i]*TLMModelWeights[TLMOffO+d*TLMEmbed+i];
    if(!TLMFiniteValue(value)) {
      TLMForwardFreeBuffers(x,q,k,v,weights,context_vec,hidden,ff_vec);
      return 0;
    }
    hidden[d]=value;
  }
  for(i=0;i<TLMFF;i++) {
    value=TLMModelWeights[TLMOffFB+i];
    for(d=0;d<TLMEmbed;d++)
      value+=hidden[d]*TLMModelWeights[TLMOffF+i*TLMEmbed+d];
    if(!TLMFiniteValue(value)) {
      TLMForwardFreeBuffers(x,q,k,v,weights,context_vec,hidden,ff_vec);
      return 0;
    }
    if(value<0) value=0;
    ff_vec[i]=value;
  }
  for(d=0;d<TLMEmbed;d++) {
    value=hidden[d];
    for(i=0;i<TLMFF;i++)
      value+=ff_vec[i]*TLMModelWeights[TLMOffG+d*TLMFF+i];
    hidden[d]=value+TLMModelWeights[TLMOffGB+d];
    if(!TLMFiniteValue(hidden[d])) {
      TLMForwardFreeBuffers(x,q,k,v,weights,context_vec,hidden,ff_vec);
      return 0;
    }
  }
  best=0;
  for(i=0;i<TLMVocab;i++) {
    value=TLMModelWeights[TLMOffOutB+i];
    for(d=0;d<TLMEmbed;d++)
      value+=hidden[d]*TLMModelWeights[TLMOffOut+i*TLMEmbed+d];
    if(!TLMFiniteValue(value)) {
      TLMForwardFreeBuffers(x,q,k,v,weights,context_vec,hidden,ff_vec);
      return 0;
    }
    logits[i]=value;
    if(i==0||value>logits[best]) best=i;
  }
  TLMForwardFreeBuffers(x,q,k,v,weights,context_vec,hidden,ff_vec);
  return 1;
}

