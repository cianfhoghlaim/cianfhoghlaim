lav_surveys <- read.csv("/Users/seasta/Library/Mobile Documents/com~apple~CloudDocs/College/2020:2021/Education/ED411 - Final Year Symposium/Research Project/Plickers Data/3. Length, Area, Volume/Surveys-Table 1.csv")


lav_surveys[lav_surveys == 'A'] = 'Strongly Agree'
lav_surveys[lav_surveys == 'B'] = 'Agree'
lav_surveys[lav_surveys == '-'] = 'Neutral'
lav_surveys[lav_surveys == 'C'] = 'Disagree'
lav_surveys[lav_surveys == 'D'] = 'Strongly Disagree'

names(lav_surveys) = lav_surveys[1,]
lav_surveys <- lav_surveys[-c(1,2,3),]


pre_lav = lav_surveys[,1:5]
post_lav = lav_surveys[,6:10]


for(i in colnames(pre_lav)){
  pre_lav[[i]] <- as.factor(pre_lav[[i]])
  pre_lav[[i]] <- factor(pre_lav[[i]], levels=c('Strongly Disagree', 'Disagree','Neutral','Agree','Strongly Agree'))
  post_lav[[i]] <- as.factor(post_lav[[i]])
  post_lav[[i]] <- factor(post_lav[[i]], levels=c('Strongly Disagree', 'Disagree','Neutral','Agree','Strongly Agree'))
}

pre_lav$Student <- c(1:8)
post_lav$Student <- c(1:8)
pre_lav$Group <- 'Before'
post_lav$Group <- 'After'

lav_likert <- rbind(pre_lav,post_lav)
lav_likert$Topic <- 'Length-Area-Volume'
lav_likert$Summed = NA
for(i in 1:nrow(lav_likert)) {
  likert_num <- sum(as.numeric(lav_likert[i,1:5])-3)
  lav_likert[i,'Summed'] <-  likert_num
}

plot(likert(lav_likert[lav_likert$Group=='Before',1:5]), group.order = names(lav_likert[1:5]))+ggtitle("I feel comfortable sharing my opinions about problems involving...")+theme(plot.title = element_text(hjust = 0.5))
plot(likert(lav_likert[lav_likert$Group=='After',1:5]), group.order = names(lav_likert[1:5]))+ggtitle("I feel comfortable sharing my opinions about problems involving...")+theme(plot.title = element_text(hjust = 0.5))



lav_likert$Group <- as.factor(lav_likert$Group)
levels(lav_likert$Group) = (c("After", "Before"))

names(lav_likert)[1:5] <- c("1. Units", "2. Rectangles", "3. Circles", "4. Volume", "5. Surface Area")
lav_likert_obj <- likert(lav_likert[,1:5], grouping = lav_likert$Group)

plot(lav_likert_obj, plot.percents = TRUE)+ggtitle("I feel comfortable sharing my opinions about problems involving...")+theme(plot.title = element_text(hjust = 0.5))

summary(lav_likert_obj)


wilcox.test(lav_median$`c(pretest1, pretest2, pretest3, pretest4, pretest5)`, lav_median$`c(posttest1, posttest2, posttest3, posttest4, posttest5)`, paired = T, alternative = 'greater')


median(as.numeric(lav_likert$`1. Units`[1:8]))
median(as.numeric(lav_likert$`1. Units`[9:16]))

median(as.numeric(lav_likert$`2. Rectangles`[1:8]))
median(as.numeric(lav_likert$`2. Rectangles`[9:16]))

median(as.numeric(lav_likert$`3. Circles`[1:8]))
median(as.numeric(lav_likert$`3. Circles`[9:16]))

median(as.numeric(lav_likert$`4. Volume`[1:8]))
median(as.numeric(lav_likert$`4. Volume`[9:16]))

median(as.numeric(lav_likert$`5. Surface Area`[1:8]))
median(as.numeric(lav_likert$`5. Surface Area`[9:16]))


results <- likert(lav_likert[,1:5], grouping = lav_likert$Group)

likert.bar.plot(results,plot.percents=TRUE, centered=TRUE)+ggtitle("I feel comfortable sharing my opinions about problems involving...")+theme(plot.title = element_text(hjust = 0.5))+  theme(strip.text=element_text(size=14), axis.text = element_text(size=12))

for(i in 1:nrow(lav_likert)) {
  likert_num <- sum(as.numeric(lav_likert[i,1:5]))
  lav_likert[i,'Summed'] <-  likert_num
}
lav_likert$Summed_Avg <- lav_likert$Summed/5
