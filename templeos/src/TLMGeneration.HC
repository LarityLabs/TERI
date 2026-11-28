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
