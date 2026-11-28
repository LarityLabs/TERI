#include "T:/apps/TempleLM.HC";

U8 prompt[32]="Hello";
U8 too_long[257],reply[288];
I64 i,reply_bytes;
if(!TLMModelLoadV1("T:/model.teri")) {
  "APP_SMOKE_MODEL_REJECT %d\n",TLMModelError; Exit;
}
if(!TLMChatReply(prompt,reply,288,6,0,1,1.0,1.0,77,&reply_bytes)) {
  "APP_SMOKE_REPLY_FAIL\n"; Exit;
}
if(reply_bytes!=6) { "APP_SMOKE_LENGTH_FAIL %d\n",reply_bytes; Exit; }
"APP_SMOKE_SYNTHETIC_PROMPT_OK GENERATED_BYTES=%d\n",reply_bytes;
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
