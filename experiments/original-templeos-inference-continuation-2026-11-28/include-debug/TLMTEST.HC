// Small freestanding SHA-256 implementation for TERI model-payload integrity.
// Input is a byte buffer; output is the standard 32-byte big-endian digest.
// Arithmetic intentionally uses U32 words to implement modulo-2^32 rounds.

U32 TLMRotR32(U32 x, I64 n)
{
  // HolyC promotes shifts to 64 bits; mask explicitly before returning U32.
  return ((x >> n) | (x << (32 - n))) & 0xFFFFFFFF;
}

U0 TLMHashBlock(U32 *state, U32 *w, U32 *k)
{
  I64 i;
  U32 a=state[0],b=state[1],c=state[2],d=state[3];
  U32 e=state[4],f=state[5],g=state[6],h=state[7];
  U32 s0,s1,ch,maj,t1,t2;
  for(i=16;i<64;i++) {
    s0=(TLMRotR32(w[i-15],7)^TLMRotR32(w[i-15],18)^(w[i-15]>>3))&0xFFFFFFFF;
    s1=(TLMRotR32(w[i-2],17)^TLMRotR32(w[i-2],19)^(w[i-2]>>10))&0xFFFFFFFF;
    w[i]=(w[i-16]+s0+w[i-7]+s1)&0xFFFFFFFF;
  }
  for(i=0;i<64;i++) {
    s1=(TLMRotR32(e,6)^TLMRotR32(e,11)^TLMRotR32(e,25))&0xFFFFFFFF;
    ch=((e&f)^((~e)&g))&0xFFFFFFFF;
    t1=(h+s1+ch+k[i]+w[i])&0xFFFFFFFF;
    s0=(TLMRotR32(a,2)^TLMRotR32(a,13)^TLMRotR32(a,22))&0xFFFFFFFF;
    maj=((a&b)^(a&c)^(b&c))&0xFFFFFFFF;
    t2=(s0+maj)&0xFFFFFFFF;
    h=g; g=f; f=e; e=(d+t1)&0xFFFFFFFF;
    d=c; c=b; b=a; a=(t1+t2)&0xFFFFFFFF;
  }
  state[0]=(state[0]+a)&0xFFFFFFFF; state[1]=(state[1]+b)&0xFFFFFFFF;
  state[2]=(state[2]+c)&0xFFFFFFFF; state[3]=(state[3]+d)&0xFFFFFFFF;
  state[4]=(state[4]+e)&0xFFFFFFFF; state[5]=(state[5]+f)&0xFFFFFFFF;
  state[6]=(state[6]+g)&0xFFFFFFFF; state[7]=(state[7]+h)&0xFFFFFFFF;
}

U0 TLMSha256(U8 *data, I64 len, U8 *out)
{
  U32 state[8];
  U32 words[64];
  U32 k[64];
  I64 total,block,i,j,pos,byte_pos;
  U64 bit_len;
  U32 value;
  if(len<0) return;
  state[0]=0x6A09E667; state[1]=0xBB67AE85;
  state[2]=0x3C6EF372; state[3]=0xA54FF53A;
  state[4]=0x510E527F; state[5]=0x9B05688C;
  state[6]=0x1F83D9AB; state[7]=0x5BE0CD19;
  k[0]=0x428A2F98; k[1]=0x71374491; k[2]=0xB5C0FBCF; k[3]=0xE9B5DBA5;
  k[4]=0x3956C25B; k[5]=0x59F111F1; k[6]=0x923F82A4; k[7]=0xAB1C5ED5;
  k[8]=0xD807AA98; k[9]=0x12835B01; k[10]=0x243185BE; k[11]=0x550C7DC3;
  k[12]=0x72BE5D74; k[13]=0x80DEB1FE; k[14]=0x9BDC06A7; k[15]=0xC19BF174;
  k[16]=0xE49B69C1; k[17]=0xEFBE4786; k[18]=0x0FC19DC6; k[19]=0x240CA1CC;
  k[20]=0x2DE92C6F; k[21]=0x4A7484AA; k[22]=0x5CB0A9DC; k[23]=0x76F988DA;
  k[24]=0x983E5152; k[25]=0xA831C66D; k[26]=0xB00327C8; k[27]=0xBF597FC7;
  k[28]=0xC6E00BF3; k[29]=0xD5A79147; k[30]=0x06CA6351; k[31]=0x14292967;
  k[32]=0x27B70A85; k[33]=0x2E1B2138; k[34]=0x4D2C6DFC; k[35]=0x53380D13;
  k[36]=0x650A7354; k[37]=0x766A0ABB; k[38]=0x81C2C92E; k[39]=0x92722C85;
  k[40]=0xA2BFE8A1; k[41]=0xA81A664B; k[42]=0xC24B8B70; k[43]=0xC76C51A3;
  k[44]=0xD192E819; k[45]=0xD6990624; k[46]=0xF40E3585; k[47]=0x106AA070;
  k[48]=0x19A4C116; k[49]=0x1E376C08; k[50]=0x2748774C; k[51]=0x34B0BCB5;
  k[52]=0x391C0CB3; k[53]=0x4ED8AA4A; k[54]=0x5B9CCA4F; k[55]=0x682E6FF3;
  k[56]=0x748F82EE; k[57]=0x78A5636F; k[58]=0x84C87814; k[59]=0x8CC70208;
  k[60]=0x90BEFFFA; k[61]=0xA4506CEB; k[62]=0xBEF9A3F7; k[63]=0xC67178F2;
  bit_len=len(U64)*8;
  total=((len+9+63)/64)*64;
  for(block=0;block<total;block+=64) {
    for(i=0;i<16;i++) {
      value=0;
      for(j=0;j<4;j++) {
        pos=block+i*4+j;
        if(pos<len) value=(value<<8)|data[pos];
        else if(pos==len) value=(value<<8)|0x80;
        else if(pos>=total-8) {
          byte_pos=total-1-pos;
          value=(value<<8)|((bit_len>>(byte_pos*8))&0xFF);
        } else value=value<<8;
      }
      words[i]=value;
    }
    TLMHashBlock(state,words,k);
  }
  for(i=0;i<8;i++) {
    out[i*4+0]=(state[i]>>24)&0xFF;
    out[i*4+1]=(state[i]>>16)&0xFF;
    out[i*4+2]=(state[i]>>8)&0xFF;
    out[i*4+3]=state[i]&0xFF;
  }
}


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
  x=p[off](U32)|(p[off+1](U32)<<8)|(p[off+2](U32)<<16)|(p[off+3](U32)<<24);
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


I64 TLMTokenizerEncode(U8 *input,I64 input_bytes,I64 *tokens,I64 capacity,
                       I64 *token_count)
{
  I64 i;
  TLMTokenizerError=0;
  if(token_count) *token_count=0;
  if(!token_count||input_bytes<0||capacity<0||input_bytes>capacity||
     (input_bytes&&!input)|| (input_bytes&&!tokens)) {
    TLMTokenizerError=2; return 0;
  }
  if(TLMTokenizer!=1||TLMVocab!=128) {
    TLMTokenizerError=1; return 0;
  }
  for(i=0;i<input_bytes;i++) {
    if(input[i]<128) tokens[i]=input[i];
    else tokens[i]=63;
  }
  *token_count=input_bytes;
  return 1;
}

U0 ProbeForward()
{
  U8 prompt[6]="Hello";
  I64 tokens[8],token_count,i,best;
  F64 *logits;
  token_count=0;
  "PROBE_STAGE_FORWARD_START\n";
  if(!TLMModelWeights) { "PROBE_FORWARD_FAIL model_not_loaded\n"; return; }
  if(!TLMTokenizerEncode(prompt,5,tokens,8,&token_count)) {
    "PROBE_FORWARD_FAIL tokenize error=%d\n",TLMTokenizerError; return;
  }
  "PROBE_STAGE_FORWARD_TOKENS count=%d ids=",token_count;
  for(i=0;i<token_count;i++) "%d ",tokens[i];
  "\n";
  logits=MAlloc(TLMVocab*sizeof(F64));
  if(!logits) { "PROBE_FORWARD_FAIL alloc\n"; return; }
  "PROBE_STAGE_TLMFORWARDLAST_BEGIN\n";
  if(!TLMForwardLast(tokens,token_count,logits)) {
    "PROBE_FORWARD_FAIL TLMForwardLast\n"; return;
  }
  "PROBE_STAGE_TLMFORWARDLAST_OK\n";
  best=0;
  for(i=1;i<TLMVocab;i++) if(logits[i]>logits[best]) best=i;
  "PROBE_NEXT_TOKEN_ID=%d NEXT_LOGIT=%f\n",best,logits[best];
  "PROBE_FORWARD_DONE\n";
}

U0 ProbeLoad()
{
  U8 prompt[6]="Hello";
  I64 tokens[8],token_count,i;
  token_count=0;
  "PROBE_STAGE_LOAD_START\n";
  "PROBE_STAGE_MODEL_LOAD_BEGIN\n";
  if(!TLMModelLoadV1("C:/MODEL.TER")) {
    "PROBE_MODEL_LOAD_FAIL error=%d\n",TLMModelError; return;
  }
  "PROBE_MODEL_LOAD_OK vocab=%d embed=%d context=%d ff=%d params=%d\n",
    TLMVocab,TLMEmbed,TLMContext,TLMFF,TLMParameterCount;
  "PROBE_STAGE_TOKENIZE_BEGIN\n";
  if(!TLMTokenizerEncode(prompt,5,tokens,8,&token_count)) {
    "PROBE_TOKENIZE_FAIL error=%d\n",TLMTokenizerError; return;
  }
  "PROBE_TOKENIZE_OK count=%d ids=",token_count;
  for(i=0;i<token_count;i++) "%d ",tokens[i];
  "\nPROBE_LOAD_PHASE_DONE\n";
}
