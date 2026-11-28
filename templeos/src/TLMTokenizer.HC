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
