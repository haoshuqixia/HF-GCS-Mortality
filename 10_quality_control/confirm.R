library(sandwich)

library(cmprsk)
options(digits=16)
setwd("04_Derived_Data")
for(d in c('m','e')){
 a=read.csv(paste0(d,"cif.csv"))
 s=cuminc(a$exitday,a$event,a$grp)
 write.csv(data.frame(test=s$Tests["1","stat"],p=s$Tests["1","pv"],endpoint=sapply(0:3,function(j) tail(s[[paste(j,1)]]$est,1))),paste0(d,'gray_check.csv'),row.names=FALSE)
}
meta=read.csv("check_list.csv",stringsAsFactors=FALSE,na.strings='')
for(i in seq_len(nrow(meta))){
 r=meta[i,];a=read.csv(paste0("verify",i-1,".csv"),check.names=FALSE)
 K=sort(unique(a$grp));C=if(is.na(r$cols))NULL else scale(as.matrix(a[,strsplit(r$cols," ")[[1]],drop=FALSE]),center=TRUE,scale=TRUE)*sqrt(nrow(a)/(nrow(a)-1))
 Z=cbind(sapply(K[-1],function(j) as.numeric(a$grp==j)),C)
 m=glm(a$death~Z,family=binomial(),control=glm.control(epsilon=1e-12))
 stopifnot(m$converged)
 b=coef(m);V=if(r$db=='m')vcovHC(m,type="HC0") else vcovCL(m,cluster=a$site,type='HC1',cadjust=TRUE)
 se=sqrt(diag(V));q=sapply(K,function(j){z=Z;z[,1:(length(K)-1)]=0;if(j>0)z[,which(K==j)-1]=1;mean(plogis(cbind(1,z)%*%b))})
 write.csv(data.frame(b=b,se=se,OR=exp(b),lo=exp(b-qnorm(.975)*se),hi=exp(b+qnorm(.975)*se),p=2*pnorm(-abs(b/se))),paste0('cmp',i,'.csv'),row.names=FALSE)
 write.csv(data.frame(risk=q,rd=q-q[1]),paste0('risk',i,'.csv'),row.names=FALSE)
}
