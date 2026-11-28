#include "T:/src/TLMSha256.HC";
#include "T:/src/TLMModelV1.HC";
I64 tokens[12],i;
F64 logits[1024];
if(TLMModelLoadV1("T:/same-size-corrupt.teri")||TLMModelError!=12) {
  "CHECKSUM_REJECTION_FAIL %d\n",TLMModelError; Exit;
}
"SAME_SIZE_CORRUPTION_REJECTED\n";
if(TLMModelLoadV1("T:/truncated.teri")||TLMModelError!=11) {
  "TRUNCATION_REJECTION_FAIL %d\n",TLMModelError; Exit;
}
"TRUNCATED_FILE_REJECTED\n";
if(TLMModelLoadV1("T:/bad-version.teri")||TLMModelError!=4) {
  "VERSION_REJECTION_FAIL %d\n",TLMModelError; Exit;
}
"UNKNOWN_VERSION_REJECTED\n";
if(TLMModelLoadV1("T:/bad-architecture.teri")||TLMModelError!=17) {
  "ARCHITECTURE_REJECTION_FAIL %d\n",TLMModelError; Exit;
}
"UNKNOWN_ARCHITECTURE_REJECTED\n";
if(TLMModelLoadV1("T:/bad-tokenizer.teri")||TLMModelError!=18) {
  "TOKENIZER_REJECTION_FAIL %d\n",TLMModelError; Exit;
}
"UNKNOWN_TOKENIZER_REJECTED\n";
if(TLMModelLoadV1("T:/bad-reserved.teri")||TLMModelError!=6) {
  "RESERVED_REJECTION_FAIL %d\n",TLMModelError; Exit;
}
"RESERVED_BYTE_REJECTED\n";
if(TLMModelLoadV1("T:/bad-dimensions.teri")||TLMModelError!=8) {
  "DIMENSION_REJECTION_FAIL %d\n",TLMModelError; Exit;
}
"INVALID_DIMENSION_REJECTED\n";
if(TLMModelLoadV1("T:/tokenizer-vocabulary-mismatch.teri")||TLMModelError!=18) {
  "TOKENIZER_VOCAB_REJECTION_FAIL %d\n",TLMModelError; Exit;
}
"TOKENIZER_VOCAB_MISMATCH_REJECTED\n";
if(TLMModelLoadV1("T:/nonfinite-weight.teri")||TLMModelError!=14) {
  "NONFINITE_WEIGHT_REJECTION_FAIL %d\n",TLMModelError; Exit;
}
"NONFINITE_WEIGHT_REJECTED\n";
if(!TLMModelLoadV1("T:/overflowing-attention.teri")) {
  "OVERFLOW_FIXTURE_LOAD_FAIL %d\n",TLMModelError; Exit;
}
tokens[0]=85; tokens[1]=48; tokens[2]=32; tokens[3]=84;
tokens[4]=101; tokens[5]=115; tokens[6]=116; tokens[7]=40;
tokens[8]=41; tokens[9]=32; tokens[10]=123; tokens[11]=10;
if(TLMForwardLast(tokens,12,logits)) { "NUMERIC_OVERFLOW_ACCEPTED\n"; Exit; }
"NUMERIC_OVERFLOW_REJECTED\n";
TLMModelFree;
"MODEL_REJECTION_SMOKE_PASS\n";
Exit;
