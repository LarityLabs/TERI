U0 IsoProbe()
{
  CDrv *dv=Let2Drv('U');
  U8 *dir=CAlloc(2048),*want="HELLO.HC";
  I64 off,rec_len,name_len,i,extent,size;
  Bool found;
  DskCacheInvalidate(Let2Drv('U'));
  Print("ISO_META fs=%X root=%X spc=%X\n",dv->fs_type,dv->root_clus,dv->spc);
  if (dv->spc!=4) {
    Print("ISO_META_MISMATCH\n");
    goto done;
  }
  if (!BlkRead(dv,dir,96,4)) {
    Print("ISO_ROOT_READ_FAIL\n");
    goto done;
  }
  for (off=0;off<2048;) {
    rec_len=dir[off];
    if (!rec_len) break;
    if (rec_len<34 || off+rec_len>2048) {
      Print("ISO_BAD_RECORD off=%X len=%X\n",off,rec_len);
      goto done;
    }
    name_len=dir[off+32];
    if (name_len==20) {
      found=TRUE;
      for (i=0;i<8;i++)
        if (dir[off+34+2*i] || dir[off+35+2*i]!=want[i]) found=FALSE;
      if (dir[off+50] || dir[off+51]!=';' || dir[off+52] || dir[off+53]!='1') found=FALSE;
      if (found) {
        extent=dir[off+2](U32);
        size=dir[off+10](U32);
        Print("HELLO_RECORD off=%X extent=%X size=%X\n",off,extent,size);
        if (extent==25 && size==25)
          Print("HELLO_RECORD_OK\n");
        else
          Print("HELLO_RECORD_MISMATCH\n");
        goto done;
      }
    }
    off+=rec_len;
  }
  Print("HELLO_RECORD_NOT_FOUND\n");
 done:
  Free(dir);
}
            