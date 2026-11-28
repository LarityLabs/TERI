#include "T:/src/TLMSha256.HC";
#include "T:/src/TLMModelV1.HC";
#include "T:/src/TLMTokenizer.HC";
#include "T:/src/TLMGeneration.HC";
I64 prompt[12],sample_a[20],sample_b[20],edge_tokens[65],stop_tokens[1];
I64 generated_a,generated_b,i,best,generated,sample_rng,sample_token;
I64 encoded[5],encoded_count,decoded_count;
F64 logits[1024],saved_logits[128],difference,sampler_logits[1024],bad_temperature;
U8 nan_bits[8],input_bytes[5],output_bytes[5];
if(!TLMModelLoadV1("T:/model.teri")) {
  "MODEL_REJECT %d\n",TLMModelError;
  Exit;
}
prompt[0]=85; prompt[1]=48; prompt[2]=32; prompt[3]=84;
prompt[4]=101; prompt[5]=115; prompt[6]=116; prompt[7]=40;
prompt[8]=41; prompt[9]=32; prompt[10]=123; prompt[11]=10;
if(!TLMForwardLast(prompt,12,logits)) { "PROMPT_FORWARD_FAIL\n"; Exit; }
for(i=0;i<TLMVocab;i++) saved_logits[i]=logits[i];
TLMModelFree;
if(!TLMModelLoadV1("T:/model.teri")) { "COLD_RELOAD_FAIL %d\n",TLMModelError; Exit; }
if(!TLMForwardLast(prompt,12,logits)) { "RELOAD_FORWARD_FAIL\n"; Exit; }
difference=0;
for(i=0;i<TLMVocab;i++) if(Abs(logits[i]-saved_logits[i])>difference)
  difference=Abs(logits[i]-saved_logits[i]);
if(difference>1e-12) { "COLD_RELOAD_MISMATCH %.15f\n",difference; Exit; }
"COLD_RELOAD_OK %.15f\n",difference;

input_bytes[0]=0; input_bytes[1]=65; input_bytes[2]=127;
input_bytes[3]=128; input_bytes[4]=255;
if(!TLMTokenizerEncode(input_bytes,5,encoded,5,&encoded_count)||encoded_count!=5) {
  "TOKENIZER_ENCODE_FAIL %d\n",TLMTokenizerError; Exit;
}
if(encoded[0]!=0||encoded[1]!=65||encoded[2]!=127||encoded[3]!=63||encoded[4]!=63) {
  "TOKENIZER_MAPPING_FAIL\n"; Exit;
}
if(!TLMTokenizerDecode(encoded,5,output_bytes,5,&decoded_count)||decoded_count!=5) {
  "TOKENIZER_DECODE_FAIL %d\n",TLMTokenizerError; Exit;
}
if(output_bytes[0]!=0||output_bytes[1]!=65||output_bytes[2]!=127||
   output_bytes[3]!=63||output_bytes[4]!=63) { "TOKENIZER_ROUNDTRIP_FAIL\n"; Exit; }
if(TLMTokenizerEncode(input_bytes,5,encoded,4,&encoded_count)||
   TLMTokenizerError!=2||encoded_count) { "TOKENIZER_CAPACITY_FAIL\n"; Exit; }
encoded[0]=128;
if(TLMTokenizerDecode(encoded,1,output_bytes,5,&decoded_count)||
   TLMTokenizerError!=3||decoded_count) { "TOKENIZER_ID_FAIL\n"; Exit; }
"TOKENIZER_TESTS_OK\n";

for(i=0;i<TLMContext;i++) edge_tokens[i]=32;
if(!TLMForwardLast(edge_tokens,TLMContext,logits)) { "CONTEXT_LIMIT_FAIL\n"; Exit; }
if(TLMForwardLast(edge_tokens,TLMContext+1,logits)) { "CONTEXT_OVERFLOW_ACCEPTED\n"; Exit; }
if(TLMGenerate(edge_tokens,TLMContext+1,TLMContext+1,0,NULL,0,0,0,1.0,
   1.0,0,77,&generated)) { "OVERSIZED_PROMPT_ACCEPTED\n"; Exit; }
if(TLMGenerationError!=2||generated) { "OVERSIZED_PROMPT_STATUS_FAIL\n"; Exit; }
"CONTEXT_BOUNDARY_OK\n";

for(i=0;i<TLMVocab;i++) sampler_logits[i]=0;
sampler_logits[1]=10;
sample_rng=77;
if(!TLMSampleToken(sampler_logits,TLMVocab,NULL,0,0,1.0,0,0,1.0,
   &sample_rng,&sample_token)||sample_token!=1) { "GREEDY_SAMPLER_FAIL\n"; Exit; }
if(!TLMSampleToken(sampler_logits,TLMVocab,NULL,0,0,1.0,0.8,1,0.9,
   &sample_rng,&sample_token)||sample_token!=1) { "TOPK_SAMPLER_FAIL\n"; Exit; }
nan_bits[0]=0; nan_bits[1]=0; nan_bits[2]=0; nan_bits[3]=0;
nan_bits[4]=0; nan_bits[5]=0; nan_bits[6]=0xF8; nan_bits[7]=0x7F;
MemCpy(&bad_temperature,nan_bits,8);
if(TLMSampleToken(sampler_logits,TLMVocab,NULL,0,0,1.0,bad_temperature,0,
   1.0,&sample_rng,&sample_token)) { "NAN_PARAMETER_ACCEPTED\n"; Exit; }
sampler_logits[0]=1e301;
if(TLMSampleToken(sampler_logits,TLMVocab,NULL,0,0,1.0,0.8,0,1.0,
   &sample_rng,&sample_token)) { "NONFINITE_LOGIT_ACCEPTED\n"; Exit; }
"SAMPLER_EDGE_CASES_OK\n";

prompt[0]=-1;
if(TLMGenerate(prompt,12,20,8,NULL,0,0.8,8,0.9,1.1,12,77,&generated)) {
  "INVALID_TOKEN_ACCEPTED\n"; Exit;
}
if(TLMGenerationError!=3||generated) { "INVALID_TOKEN_STATUS_FAIL %d\n",TLMGenerationError; Exit; }
prompt[0]=85;
if(TLMGenerate(prompt,12,12,8,NULL,0,0.8,8,0.9,1.1,12,77,&generated)) {
  "CAPACITY_OVERFLOW_ACCEPTED\n"; Exit;
}
if(TLMGenerationError!=2||generated) { "CAPACITY_STATUS_FAIL %d\n",TLMGenerationError; Exit; }
for(i=0;i<12;i++) { sample_a[i]=prompt[i]; sample_b[i]=prompt[i]; }
if(!TLMGenerate(sample_a,12,20,8,NULL,0,0.8,8,0.9,1.1,12,77,&generated_a)) {
  "SAMPLE_A_FAIL %d\n",TLMGenerationError; Exit;
}
if(!TLMGenerate(sample_b,12,20,8,NULL,0,0.8,8,0.9,1.1,12,77,&generated_b)) {
  "SAMPLE_B_FAIL %d\n",TLMGenerationError; Exit;
}
if(generated_a!=8||generated_b!=8) { "SAMPLE_COUNT_FAIL\n"; Exit; }
for(i=0;i<20;i++) if(sample_a[i]!=sample_b[i]) { "DETERMINISM_FAIL\n"; Exit; }
"DETERMINISM_OK SEED=77 TOKENS=";
for(i=12;i<20;i++) "%d ",sample_a[i];
"\n";

if(!TLMForwardLast(prompt,12,logits)) { "STOP_FORWARD_FAIL\n"; Exit; }
best=0; for(i=1;i<TLMVocab;i++) if(logits[i]>logits[best]) best=i;
stop_tokens[0]=best;
for(i=0;i<12;i++) sample_a[i]=prompt[i];
if(!TLMGenerate(sample_a,12,20,8,stop_tokens,1,0,0,1,1.0,0,77,&generated)) {
  "STOP_GENERATE_FAIL %d\n",TLMGenerationError; Exit;
}
if(generated!=1||sample_a[12]!=best) { "STOP_CONDITION_FAIL\n"; Exit; }
"STOP_CONDITION_OK TOKEN=%d\n",best;
"GENERATION_SMOKE_PASS\n";
TLMModelFree;
Exit;
