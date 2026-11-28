#include "T:/src/TLMSha256.HC";
#include "T:/src/TLMModelV1.HC";
I64 tokens[76],ctx_tokens[256];
F64 logits[1024];
I64 i,j,d,n,start,best;
if(!TLMModelLoadV1("T:/model.teri")) {
  "MODEL_REJECT %d\n",TLMModelError;
  Exit;
}
"MODEL_OK %d %d %d %d %d %d %d %d %d\n",
  TLMVocab,TLMEmbed,TLMContext,TLMFF,TLMParameterCount,TLMPayloadBytes,
  TLMDType,TLMArchitecture,TLMTokenizer;
tokens[0]=85; tokens[1]=48; tokens[2]=32; tokens[3]=84;
tokens[4]=101; tokens[5]=115; tokens[6]=116; tokens[7]=40;
tokens[8]=41; tokens[9]=32; tokens[10]=123; tokens[11]=10;
for(i=12;i<76;i++) {
  n=i;
  if(n>TLMContext) n=TLMContext;
  start=i-n;
  for(j=0;j<n;j++) ctx_tokens[j]=tokens[start+j];
  if(!TLMForwardLast(ctx_tokens,n,logits)) {
    "FORWARD_REJECT %d\n",i;
    TLMModelFree;
    Exit;
  }
  if(i==12) for(d=0;d<TLMVocab;d++) "FIRST %d %.9f\n",d,logits[d];
  best=0;
  for(d=1;d<TLMVocab;d++) if(logits[d]>logits[best]) best=d;
  tokens[i]=best;
  "TOKEN %d\n",best;
}
"GENERATED: ";
for(i=0;i<76;i++) "%c",tokens[i];
"\n";
TLMModelFree;
Exit;

