R <- Sys.getenv("PROJECT_ROOT")
ids <- c("M0", "V_agesex", "V_ctrl", "O_b03", "V_agesex_b03", "V_ctrl_b03", "O_b04", "V_agesex_b04", "V_ctrl_b04",
         "O_b03_1822", "O_b04_1822")
sig <- NULL; eff <- NULL
for (id in ids) {
  f <- readRDS(file.path(R, "키트/결과", id, "model.rds"))
  q <- f$summary.hyperpar["Precision for area", c("0.025quant", "0.5quant", "0.975quant")]
  s <- 1 / sqrt(as.numeric(q))
  od <- f$summary.hyperpar[grep("overdispersion", rownames(f$summary.hyperpar)), "0.5quant"]
  sig <- rbind(sig, data.frame(id = id, sd = s[2], sd_lo = s[3], sd_hi = s[1],
                               phi = f$summary.hyperpar["Phi for area", "0.5quant"], rho = od[1]))
  a <- f$summary.random$area[1:229, ]
  eff <- rbind(eff, data.frame(id = id, area = a$ID, mean = a$mean, lo = a$`0.025quant`, hi = a$`0.975quant`))
}
write.csv(sig, file.path(R, "산출/05_district_sd.csv"), row.names = FALSE)
write.csv(eff, file.path(R, "산출/05_district_effects.csv"), row.names = FALSE)
cat("ok\n")
