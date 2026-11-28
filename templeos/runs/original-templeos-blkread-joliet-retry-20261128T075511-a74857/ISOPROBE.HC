U0 IsoProbe()
{
  CDrv *dv=Let2Drv('U');
  U8 *dir=CAlloc(2048),*data=CAlloc(512);
  I64 off,rec_len,name_len,i,extent=0,size=0,found=FALSE,blk;
  U64 hash=0xCBF29CE484222325;
  U8 *want="HELLO.HC";
  Print("ISO_PROBE_START root=%X spc=%X\n",dv->root_clus,dv->spc);
  blk=dv->root_clus*dv->spc;
  if (!BlkRead(dv,dir,blk,4)) {
    Print("ISO_PROBE_ROOT_READ_FAIL\n");
    goto done;
  }
  for (off=0;off<2048;) {
    rec_len=dir[off];
    if (!rec_len) break;
    if (rec_len<34 || off+rec_len>2048) {
      Print("ISO_PROBE_BAD_RECORD off=%X len=%X\n",off,rec_len);
      goto done;
    }
    name_len=dir[off+32];
    if (name_len>=18 && !(name_len&1)) {
      found=TRUE;
      for (i=0;i<8;i++)
        if (dir[off+34+2*i]!=want[i]) found=FALSE;
      if (dir[off+34+16]!=';') found=FALSE;
      if (found) {
        extent=dir[off+2](U32);
        size=dir[off+10](U32);
        break;
      }
    }
    off+=rec_len;
  }
  if (!found) {
    Print("ISO_PROBE_FILE_NOT_FOUND\n");
    goto done;
  }
  Print("ISO_PROBE_ENTRY off=%X name_len=%X extent=%X size=%X\n",off,name_len,extent,size);
  if (size!=25) {
    Print("ISO_PROBE_UNEXPECTED_SIZE=%X\n",size);
    goto done;
  }
  if (!BlkRead(dv,data,extent*dv->spc,(size+511)>>9)) {
    Print("ISO_PROBE_FILE_READ_FAIL\n");
    goto done;
  }
  for (i=0;i<size;i++) hash=(hash^data[i])*0x100000001B3;
  Print("ISO_PROBE_BYTES=");
  for (i=0;i<size;i++) Print("%02X",data[i]);
  Print("\nISO_PROBE_FNV64=%X\nISO_PROBE_DONE\n",hash);
 done:
  Free(data);
  Free(dir);
}
