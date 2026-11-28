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

