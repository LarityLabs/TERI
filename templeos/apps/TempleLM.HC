// TempleLM interactive prompt prototype.
// Load this file, then call TLMChatApp.
// The bundled baseline is a smoke artifact; its output is often whitespace.

#include "T:/src/TLMSha256.HC";
#include "T:/src/TLMModelV1.HC";
#include "T:/src/TLMTokenizer.HC";
#include "T:/src/TLMGeneration.HC";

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
  if(!TLMModelWeights&&!TLMModelLoadV1("T:/model.teri")) {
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
