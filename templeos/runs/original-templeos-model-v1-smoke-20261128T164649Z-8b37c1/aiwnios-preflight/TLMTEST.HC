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
  bit_len=(U64)len*8;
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


// Native byte-to-token mapping for TERIModel tokenizer code 1.
// ASCII bytes are identity-mapped; bytes >= 128 become '?' (token 63).

I64 TLMTokenizerError=0;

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

I64 TLMTokenizerDecode(I64 *tokens,I64 token_count,U8 *output,I64 capacity,
                       I64 *output_bytes)
{
  I64 i;
  TLMTokenizerError=0;
  if(output_bytes) *output_bytes=0;
  if(!output_bytes||token_count<0||capacity<0||token_count>capacity||
     (token_count&&!tokens)|| (token_count&&!output)) {
    TLMTokenizerError=2; return 0;
  }
  if(TLMTokenizer!=1||TLMVocab!=128) {
    TLMTokenizerError=1; return 0;
  }
  for(i=0;i<token_count;i++) {
    if(tokens[i]<0||tokens[i]>=128) {
      TLMTokenizerError=3; return 0;
    }
    output[i]=tokens[i];
  }
  *output_bytes=token_count;
  return 1;
}

// Bounded generation and deterministic temperature/top-k/top-p sampling.
// Include TLMModelV1.HC first. PRNG is Park-Miller for portable reproducibility.

I64 TLMV1MaxGeneration=100000;
I64 TLMGenerationError=0;

U32 TLMRandomNext(I64 *state)
{
  I64 next;
  if(!state) return 0;
  if(*state<=0||*state>=2147483647) {
    *state=*state%2147483647;
    if(*state<=0) *state+=2147483646;
  }
  next=(*state*16807)%2147483647;
  if(next<=0) next=1;
  *state=next;
  return next;
}

I64 TLMSampleToken(F64 *logits,I64 vocab,I64 *history,I64 history_count,
                   I64 repeat_window,F64 repetition_penalty,F64 temperature,
                   I64 top_k,F64 top_p,I64 *rng_state,I64 *token)
{
  I64 i,j,key,best,keep,cutoff,seen_start,selected;
  F64 *scores,*probabilities;
  I64 *order,*seen;
  F64 value,max_score,sum,cumulative,draw;
  if(!logits||!rng_state||!token||vocab<1||vocab>TLMV1MaxVocab)
    return 0;
  if(history_count<0||repeat_window<0||repeat_window>TLMV1MaxGeneration)
    return 0;
  if(history_count&&!history) return 0;
  if(temperature!=temperature||temperature<0||temperature>1e6) return 0;
  if(repetition_penalty!=repetition_penalty||repetition_penalty<1.0||
     repetition_penalty>1e6) return 0;
  if(top_k<0||top_k>vocab) return 0;
  if(top_p!=top_p||top_p<=0||top_p>1.0) return 0;
  scores=MAlloc(vocab*sizeof(F64));
  probabilities=MAlloc(vocab*sizeof(F64));
  order=MAlloc(vocab*sizeof(I64));
  seen=MAlloc(vocab*sizeof(I64));
  if(!scores||!probabilities||!order||!seen) {
    if(scores) Free(scores); if(probabilities) Free(probabilities);
    if(order) Free(order); if(seen) Free(seen);
    return 0;
  }
  for(i=0;i<vocab;i++) seen[i]=0;
  seen_start=history_count-repeat_window;
  if(seen_start<0) seen_start=0;
  for(i=seen_start;i<history_count;i++) {
    if(history[i]<0||history[i]>=vocab) {
      Free(scores); Free(probabilities); Free(order); Free(seen);
      return 0;
    }
    seen[history[i]]=1;
  }
  best=0;
  for(i=0;i<vocab;i++) {
    value=logits[i];
    if(value!=value||value>1e300||value<-1e300) {
      Free(scores); Free(probabilities); Free(order); Free(seen);
      return 0;
    }
    if(seen[i]&&repetition_penalty>1.0) {
      if(value>0) value/=repetition_penalty;
      if(value<0) value*=repetition_penalty;
    }
    scores[i]=value;
    if(i==0||value>scores[best]) best=i;
    order[i]=i;
  }
  if(temperature==0) {
    *token=best;
    Free(scores); Free(probabilities); Free(order); Free(seen);
    return 1;
  }
  for(i=0;i<vocab;i++) {
    scores[i]/=temperature;
    if(scores[i]!=scores[i]||scores[i]>1e300||scores[i]<-1e300) {
      Free(scores); Free(probabilities); Free(order); Free(seen);
      return 0;
    }
  }
  for(i=1;i<vocab;i++) {
    key=order[i]; j=i-1;
    while(j>=0&&scores[order[j]]<scores[key]) {
      order[j+1]=order[j]; j--;
    }
    order[j+1]=key;
  }
  keep=vocab;
  if(top_k>0&&top_k<keep) keep=top_k;
  max_score=scores[order[0]];
  sum=0;
  for(i=0;i<keep;i++) {
    probabilities[i]=Exp(scores[order[i]]-max_score);
    sum+=probabilities[i];
  }
  if(sum<=0||sum!=sum||sum>1e300) {
    Free(scores); Free(probabilities); Free(order); Free(seen);
    return 0;
  }
  for(i=0;i<keep;i++) probabilities[i]/=sum;
  cutoff=keep;
  if(top_p<1.0) {
    cumulative=0;
    for(i=0;i<keep;i++) {
      cumulative+=probabilities[i];
      if(cumulative>=top_p) { cutoff=i+1; break; }
    }
  }
  sum=0;
  for(i=0;i<cutoff;i++) sum+=probabilities[i];
  if(sum<=0||sum!=sum) {
    Free(scores); Free(probabilities); Free(order); Free(seen);
    return 0;
  }
  draw=(1.0*TLMRandomNext(rng_state))/2147483647.0;
  cumulative=0; selected=order[cutoff-1];
  for(i=0;i<cutoff;i++) {
    cumulative+=probabilities[i]/sum;
    if(draw<cumulative) { selected=order[i]; break; }
  }
  *token=selected;
  Free(scores); Free(probabilities); Free(order); Free(seen);
  return 1;
}

I64 TLMGenerationStopped(I64 token,I64 *stop_tokens,I64 stop_count)
{
  I64 i;
  for(i=0;i<stop_count;i++) if(token==stop_tokens[i]) return 1;
  return 0;
}

// Returns 1 on success; errors are reported in TLMGenerationError and leave
// *generated=0.
// Prompt and generated token IDs share the caller's bounded buffer. The prompt
// cannot exceed the model context; subsequent steps use the most recent context.
I64 TLMGenerate(I64 *tokens,I64 prompt_count,I64 token_capacity,I64 max_new,
                I64 *stop_tokens,I64 stop_count,F64 temperature,I64 top_k,
                F64 top_p,F64 repetition_penalty,I64 repeat_window,I64 seed,
                I64 *generated)
{
  I64 i,count,made,start,n,next,capacity_left;
  I64 rng_state;
  I64 *context_tokens;
  F64 *logits;
  TLMGenerationError=0;
  if(generated) *generated=0;
  if(!TLMModelWeights) { TLMGenerationError=1; return 0; }
  if(!tokens||!generated||prompt_count<1||token_capacity<prompt_count||
     prompt_count>TLMContext||max_new<0||max_new>TLMV1MaxGeneration||
     stop_count<0||stop_count>TLMV1MaxVocab) {
    TLMGenerationError=2; return 0;
  }
  capacity_left=token_capacity-prompt_count;
  if(max_new>capacity_left|| (stop_count&&!stop_tokens)) {
    TLMGenerationError=2; return 0;
  }
  if(temperature!=temperature||temperature<0||temperature>1e6||
     repetition_penalty!=repetition_penalty||repetition_penalty<1.0||
     repetition_penalty>1e6||repeat_window<0||repeat_window>TLMV1MaxGeneration||
     top_k<0||top_k>TLMVocab||
     top_p!=top_p||top_p<=0||top_p>1.0) {
    TLMGenerationError=4; return 0;
  }
  for(i=0;i<prompt_count;i++) if(tokens[i]<0||tokens[i]>=TLMVocab) {
    TLMGenerationError=3; return 0;
  }
  for(i=0;i<stop_count;i++) if(stop_tokens[i]<0||stop_tokens[i]>=TLMVocab) {
    TLMGenerationError=3; return 0;
  }
  rng_state=seed%2147483647;
  if(rng_state<=0) rng_state+=2147483646;
  context_tokens=MAlloc(TLMContext*sizeof(I64));
  logits=MAlloc(TLMVocab*sizeof(F64));
  if(!context_tokens||!logits) {
    if(context_tokens) Free(context_tokens); if(logits) Free(logits);
    TLMGenerationError=5; return 0;
  }
  count=prompt_count; made=0;
  while(made<max_new) {
    n=count; if(n>TLMContext) n=TLMContext;
    start=count-n;
    for(i=0;i<n;i++) context_tokens[i]=tokens[start+i];
    if(!TLMForwardLast(context_tokens,n,logits)) {
      Free(context_tokens); Free(logits); TLMGenerationError=6; return 0;
    }
    if(!TLMSampleToken(logits,TLMVocab,tokens,count,repeat_window,
       repetition_penalty,temperature,top_k,top_p,&rng_state,&next)) {
      Free(context_tokens); Free(logits); TLMGenerationError=6; return 0;
    }
    tokens[count]=next; count++; made++;
    if(TLMGenerationStopped(next,stop_tokens,stop_count)) break;
  }
  *generated=made;
  Free(context_tokens); Free(logits);
  return 1;
}

// TempleLM interactive prompt prototype.
// Load this file, then call TLMChatApp.
// The bundled baseline is a smoke artifact; its output is often whitespace.


I64 TLMChatMaxNewDefault=16;
I64 TLMChatMaxNewLimit=32;

// Encode one prompt and generate a reply into caller-owned storage.
// Returns 1 on success. Prompt bytes and the output are both explicitly bounded.
I64 TLMChatReply(U8 *prompt,U8 *reply,I64 reply_capacity,I64 max_new,
                 F64 temperature,I64 top_k,F64 top_p,
                 F64 repetition_penalty,I64 seed,I64 *reply_bytes)
{
  I64 tokens[288],token_count,generated,total,i;
  if(reply_bytes) *reply_bytes=0;
  if(!prompt||!reply||!reply_bytes||reply_capacity<1||
     max_new<1||max_new>TLMChatMaxNewLimit||
     temperature<0||temperature>2.0||
     top_k<0||top_k>128||top_p<=0||top_p>1.0||
     repetition_penalty<1.0||repetition_penalty>2.0)
    return 0;
  token_count=0;
  while(prompt[token_count]) {
    if(token_count>=256||token_count>=TLMContext) return 0;
    token_count++;
  }
  if(!token_count) return 0;
  if(!TLMTokenizerEncode(prompt,token_count,tokens,256,&token_count)) return 0;
  if(token_count+max_new>288||token_count+max_new>=reply_capacity) return 0;
  if(!TLMGenerate(tokens,token_count,token_count+max_new,max_new,
      NULL,0,temperature,top_k,top_p,repetition_penalty,64,seed,&generated))
    return 0;
  total=generated;
  for(i=0;i<total;i++) tokens[i]=tokens[token_count+i];
  if(!TLMTokenizerDecode(tokens,total,reply,reply_capacity-1,reply_bytes)) return 0;
  reply[total]=0;
  return 1;
}

I64 TLMChatIsExit(U8 *s)
{
  return s&&StrLen(s)==5&&s[0]=='/'&&s[1]=='e'&&s[2]=='x'&&s[3]=='i'&&s[4]=='t';
}

U0 TLMChatApp()
{
  U8 *line;
  U8 reply[288];
  I64 max_new,top_k,reply_bytes,seed;
  I64 i;
  F64 temperature,top_p,repetition_penalty;
  max_new=GetI64("Max new tokens (1..32):",TLMChatMaxNewDefault);
  if(max_new<1) max_new=1;
  if(max_new>TLMChatMaxNewLimit) max_new=TLMChatMaxNewLimit;
  temperature=GetF64("Temperature (0..2; 0 is greedy):",0.8);
  if(temperature<0) temperature=0;
  if(temperature>2.0) temperature=2.0;
  top_k=GetI64("Top-k (0 disables; 1..128):",8);
  if(top_k<0) top_k=0;
  if(top_k>128) top_k=128;
  top_p=GetF64("Top-p (0..1):",0.9);
  if(top_p<=0) top_p=0.01;
  if(top_p>1.0) top_p=1.0;
  repetition_penalty=GetF64("Repetition penalty (1..2):",1.1);
  if(repetition_penalty<1.0) repetition_penalty=1.0;
  if(repetition_penalty>2.0) repetition_penalty=2.0;
  seed=GetI64("Seed:",77);
  if(!TLMModelWeights&&!TLMModelLoadV1("T:/MODEL.TER")) {
    "TempleLM model load failed (error %d).\n",TLMModelError;
    return;
  }
  if(top_k>TLMVocab) top_k=TLMVocab;
  "TempleLM baseline smoke artifact; quality is poor and output may be whitespace-heavy.\n";
  "Prompts are independent. Type /exit to quit.\n";
  while(line=GetStr("You (max 256 bytes):")) {
    if(TLMChatIsExit(line)) { Free(line); break; }
    if(*line) {
      if(TLMChatReply(line,reply,288,max_new,temperature,top_k,top_p,
          repetition_penalty,seed,&reply_bytes)) {
        "TempleLM: ";
        for(i=0;i<reply_bytes;i++) "%c",reply[i];
        "\n";
      } else "Prompt rejected or generation failed (bounded input/runtime error).\n";
    }
    Free(line);
  }
  "TempleLM session ended by user.\n";
  TLMModelFree;
}

U0 TLMNativeSmoke(){

U8 prompt[32]="Hello";
U8 too_long[257],reply[288];
I64 i,reply_bytes;
if(!TLMModelLoadV1("T:/MODEL.TER")) {
  "APP_SMOKE_MODEL_REJECT %d\n",TLMModelError; Exit;
}
"MODEL_HEADER version=1 header_bytes=%d dtype=%d arch=%d tokenizer=%d vocab=%d embed=%d context=%d ff=%d params=%d payload=%d\n",TLMV1HeaderBytes,TLMDType,TLMArchitecture,TLMTokenizer,TLMVocab,TLMEmbed,TLMContext,TLMFF,TLMParameterCount,TLMPayloadBytes;
if(!TLMChatReply(prompt,reply,288,6,0,1,1.0,1.0,77,&reply_bytes)) {
  "APP_SMOKE_REPLY_FAIL\n"; Exit;
}
if(reply_bytes!=6) { "APP_SMOKE_LENGTH_FAIL %d\n",reply_bytes; Exit; }
"APP_SMOKE_SYNTHETIC_PROMPT_OK GENERATED_BYTES=%d\n",reply_bytes;
"REPLY_HEX="; for(i=0;i<reply_bytes;i++) "%02X",reply[i]; "\n";
for(i=0;i<257;i++) too_long[i]='A';
too_long[256]=0;
if(TLMChatReply(too_long,reply,288,6,0,1,1.0,1.0,77,&reply_bytes)||reply_bytes) {
  "APP_SMOKE_CONTEXT_BOUND_FAIL\n"; Exit;
}
if(!TLMChatIsExit("/exit")||TLMChatIsExit("/exitx")) {
  "APP_SMOKE_EXIT_COMMAND_FAIL\n"; Exit;
}
"APP_SMOKE_BOUNDS_AND_EXIT_OK\n";
"APP_SMOKE_PASS\n";
TLMModelFree;
Exit;

}
