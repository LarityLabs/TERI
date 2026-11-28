#include "T:/src/TLMSha256.HC";
#include "T:/src/TLMModelV1.HC";
#include "T:/src/TLMGeneration.HC";
I64 tokens[8],generated,i,best;
F64 logits[1024];
if(!TLMModelLoadV1("T:/model.teri")) {
  "MODEL_REJECT %d\n",TLMModelError;
  Exit;
}
"MODEL_OK %d %d %d %d %d %d %d %d %d\n",
  TLMVocab,TLMEmbed,TLMContext,TLMFF,TLMParameterCount,TLMPayloadBytes,
  TLMDType,TLMArchitecture,TLMTokenizer;
tokens[0]=1; tokens[1]=4; tokens[2]=2;
if(!TLMForwardLast(tokens,3,logits)) { "FORWARD_REJECT\n"; Exit; }
for(i=0;i<TLMVocab;i++) "FIRST %d %.12f\n",i,logits[i];
if(!TLMGenerate(tokens,3,8,5,NULL,0,0,0,1.0,1.0,0,77,&generated)) {
  "GENERATION_REJECT %d\n",TLMGenerationError; Exit;
}
if(generated!=5) { "GENERATION_COUNT_FAIL %d\n",generated; Exit; }
for(i=3;i<8;i++) "TOKEN %d\n",tokens[i];
"DYNAMIC_MODEL_SMOKE_PASS\n";
TLMModelFree;
Exit;
