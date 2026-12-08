// TERI-authored diagonal-plus-rank-one operator and one SGD step.
// Aiwnios verification only; no dense weight matrix is constructed here.
F64 x[3][4]={{0.2,-0.7,1.1,0.4},{-0.3,0.8,0.5,-1.0},{1.2,0.1,-0.6,0.9}};
F64 target[3][4]={{0.1,-0.4,0.7,-0.2},{-0.5,0.3,0.0,0.8},{0.6,-0.1,0.2,-0.7}};
F64 diagonal[4]={0.5,-0.25,0.75,1.1};
F64 left[4]={0.2,0.5,-0.3,0.7};
F64 right[4]={0.1,-0.5,0.2,0.4};
F64 bias[4]={0.05,-0.1,0.2,0.3};
F64 lr=0.02;
F64 latent[3], pred[3][4], delta[3][4];
F64 grad_d[4],grad_left[4],grad_right[4],grad_bias[4],grad_x[3][4];
F64 loss=0.0,err,projected;
I64 b,i,j;

for(i=0;i<4;i++) {
  grad_d[i]=0.0; grad_left[i]=0.0; grad_right[i]=0.0; grad_bias[i]=0.0;
}
for(b=0;b<3;b++) {
  latent[b]=0.0;
  for(i=0;i<4;i++) latent[b]+=x[b][i]*left[i];
  for(j=0;j<4;j++) {
    pred[b][j]=x[b][j]*diagonal[j]+latent[b]*right[j]+bias[j];
    err=pred[b][j]-target[b][j];
    loss+=0.5*err*err/12.0;
    delta[b][j]=err/12.0;
    grad_bias[j]+=delta[b][j];
    grad_d[j]+=delta[b][j]*x[b][j];
    grad_right[j]+=delta[b][j]*latent[b];
  }
}
for(b=0;b<3;b++) {
  for(i=0;i<4;i++) {
    projected=0.0;
    for(j=0;j<4;j++) projected+=delta[b][j]*right[j];
    grad_x[b][i]=delta[b][i]*diagonal[i]+left[i]*projected;
    grad_left[i]+=x[b][i]*projected;
  }
}

"TERI_LOSS value=%.12f\n",loss;
"TERI_Y values=%.12f,%.12f,%.12f,%.12f,%.12f,%.12f,%.12f,%.12f,%.12f,%.12f,%.12f,%.12f\n",pred[0][0],pred[0][1],pred[0][2],pred[0][3],pred[1][0],pred[1][1],pred[1][2],pred[1][3],pred[2][0],pred[2][1],pred[2][2],pred[2][3];
"TERI_GD values=%.12f,%.12f,%.12f,%.12f\n",grad_d[0],grad_d[1],grad_d[2],grad_d[3];
"TERI_GLEFT values=%.12f,%.12f,%.12f,%.12f\n",grad_left[0],grad_left[1],grad_left[2],grad_left[3];
"TERI_GRIGHT values=%.12f,%.12f,%.12f,%.12f\n",grad_right[0],grad_right[1],grad_right[2],grad_right[3];
"TERI_GBIAS values=%.12f,%.12f,%.12f,%.12f\n",grad_bias[0],grad_bias[1],grad_bias[2],grad_bias[3];
"TERI_GX values=%.12f,%.12f,%.12f,%.12f,%.12f,%.12f,%.12f,%.12f,%.12f,%.12f,%.12f,%.12f\n",grad_x[0][0],grad_x[0][1],grad_x[0][2],grad_x[0][3],grad_x[1][0],grad_x[1][1],grad_x[1][2],grad_x[1][3],grad_x[2][0],grad_x[2][1],grad_x[2][2],grad_x[2][3];

for(i=0;i<4;i++) {
  diagonal[i]-=lr*grad_d[i];
  left[i]-=lr*grad_left[i];
  right[i]-=lr*grad_right[i];
  bias[i]-=lr*grad_bias[i];
}
"TERI_UPDATED_D values=%.12f,%.12f,%.12f,%.12f\n",diagonal[0],diagonal[1],diagonal[2],diagonal[3];
"TERI_UPDATED_LEFT values=%.12f,%.12f,%.12f,%.12f\n",left[0],left[1],left[2],left[3];
"TERI_UPDATED_RIGHT values=%.12f,%.12f,%.12f,%.12f\n",right[0],right[1],right[2],right[3];
"TERI_UPDATED_BIAS values=%.12f,%.12f,%.12f,%.12f\n",bias[0],bias[1],bias[2],bias[3];
Exit;
