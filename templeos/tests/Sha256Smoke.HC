#include "T:/src/TLMSha256.HC";
I64 input_size;
U8 *input=FileRead("T:/terry.bin",&input_size);
U8 digest[32];
I64 i;
if(!input) { "INPUT_READ_FAIL\n"; Exit; }
TLMSha256(input,input_size,digest);
"SHA256_BYTES %d\n",input_size;
"SHA256 ";
for(i=0;i<32;i++) "%02X",digest[i];
"\n";
Free(input);
Exit;

