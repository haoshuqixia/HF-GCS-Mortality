library(sandwich)
options(digits=16)
setwd("04_Cohort_Construction/private")
q=read.csv('Rwt_list.csv')
ans=list()
for(i in seq_len(nrow(q))){
 x=read.csv(paste0('Rwt',i-1,'.csv'));w=x$weight/mean(x$weight)
 z=scale(as.matrix(x[,4:(ncol(x)-1)]));g=factor(x$grp);y=x$death
 m=glm(y~g+z,weights=w,family=quasibinomial(),control=glm.control(epsilon=1e-12))
 stopifnot(m$converged)
 V=if(q$db[i]=='m')vcovHC(m,type='HC0') else vcovCL(m,cluster=x$site,type='HC1',cadjust=TRUE)
 b=coef(m);se=sqrt(diag(V));a=model.matrix(m);a[,2:4]=0;r0=weighted.mean(plogis(a%*%b),w);a[,3]=1;r1=weighted.mean(plogis(a%*%b),w)
 ans[[i]]=data.frame(analysis=q$tag[i],beta=b[3],se=se[3],OR=exp(b[3]),lo=exp(b[3]-qnorm(.975)*se[3]),hi=exp(b[3]+qnorm(.975)*se[3]),p=2*pnorm(-abs(b[3]/se[3])),risk=r1,rd=r1-r0)
}
write.csv(do.call(rbind,ans),'Rwt_results.csv',row.names=FALSE)
