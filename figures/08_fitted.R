suppressMessages(library(INLA))
B<-Sys.getenv("PROJECT_ROOT")
m<-readRDS(file.path(B,"키트/결과/M0/model.rds"))
d<-read.csv(file.path(B,"키트/panel.csv"))
d<-d[order(d$year,d$area),]
cat(class(m)[1], nrow(m$summary.fitted.values), nrow(d), "\n")
stopifnot(nrow(m$summary.fitted.values)==nrow(d))
write.csv(data.frame(sigungu_cd=d$sigungu_cd,year=d$year,rec=d$rec,n=d$n,fitted_p=m$summary.fitted.values$mean),file.path(B,"산출/08_fitted.csv"),row.names=FALSE)
cat(range(m$summary.fitted.values$mean), sum(d$rec)/sum(d$n), sum(m$summary.fitted.values$mean*d$n)/sum(d$n), "\n")
