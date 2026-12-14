
#Combine Pre/Post Quiz data
before <- data.frame((cbind(stats_first$Score, alg_first$Score, lav_first$Score, num_first$Score)))

names(before) <- c('Statistics', 'Algebra', 'Length, Area, Volume', 'Number')
before$Student <- c(1:8)

after <- data.frame(cbind(stats_end$Score, alg_end$Score, lav_end$Score, num_end$Score))
names(after) <- c('Statistics', 'Algebra', 'Length, Area, Volume', 'Number')
after$Student <- c(1:8)

#pre-post columns
long_before <- before %>% gather(Topic,'Pre-Score',Statistics:Number)
long_after <- after %>% gather(Topic,'Post-Score',Statistics:Number)
quiz_results <- long_before %>% right_join(long_after)



#long version
before$Group <- 'Pre'
after$Group <- 'Post'
quizes <- rbind(before,after)
long_quizes <- quizes %>% gather(Topic,Score,Statistics:Number)
long_quizes$Group <-  factor(long_quizes$Group, levels=c('Pre','Post'), ordered = T) 
long_quizes$Topic <-  factor(long_quizes$Topic, levels=c("Statistics", "Algebra", "Length, Area, Volume", "Number"), ordered = T) 
levels(long_quizes$Topic)
levels(long_quizes$Group)

 
long_quizes$Percent=long_quizes$Score/5*100



pre_scores <- long_quizes %>% group_by(Group, Topic) %>% filter(Group=='Pre') %>% select(Score)
post_scores <- long_quizes %>% group_by(Group, Topic) %>% filter(Group=='Post') %>% select(Score)

pre_likert <- summed_likert %>% group_by(Group, Topic) %>% filter(Group=='Before') %>% select(Summed)
post_likert <- summed_likert %>% group_by(Group, Topic) %>% filter(Group=='After') %>% select(Summed)

change_in_likert <- post_likert$Summed-pre_likert$Summed
hist(change_in_likert)
hist(post_likert$Summed)
long_quizes$Score[long_quizes$Group=='Pre']
summarize(n = n(),
          mean_score=mean(Score),
          median_score=median(Score),
          sd_score=sd(Score))
long_quizes %>% group_by(Group)
post_scores$likert_change = change_in_likert
post_scores$change_group = change_groups
post_scores$Pre = pre_scores$Score
post_scores$Score_change <- score_change <- post_scores$Score- pre_scores$Score



#Combine Likert test data

summed_likert <- rbind(stats_likert[(ncol(stats_likert)-3):ncol(stats_likert)],alg_likert[(ncol(alg_likert)-3):ncol(alg_likert)],lav_likert[(ncol(lav_likert)-3):ncol(lav_likert)], num_likert[(ncol(num_likert)-3):ncol(num_likert)])

rfit(Score~Pre+changed_likert_group+Topic, data=post_scores)


str(long_quizes)
long_quizes$Topic <- as.factor(long_quizes$Topic)
levels(long_quizes$Topic)
levels(long_quizes)
long_quizes$Topic <- factor(long_quizes$Topic , c("Statistics", "Algebra", "Length, Area, Volume", "Numbers"), ordered = TRUE)
#plots

boxplot.colours <- c(Pre = '#d8b266', Post = '#5ab4ac')

ggplot(long_quizes, aes(x=Topic, y=Percent, fill=Group))+geom_boxplot()+scale_fill_manual(name = "Time", values = c("#ecd9b2", "#acdbd3"))+ggtitle("Students' Plickers Quiz Results")+theme(plot.title = element_text(hjust = 0.5))+scale_colour_manual(breaks = levels(long_quizes$Group), drop = FALSE, values =boxplot.colours)
ggplot(long_quizes, aes(x=Group, y=Percent))+geom_boxplot()+geom_boxplot()+scale_fill_manual(name = "Time", values = c("blue", "gold"))+ggtitle("Students' Plickers Quiz Results")+theme(plot.title = element_text(hjust = 0.5))


ggplot(long_quizes, aes(x=Group, y=log(Percent)))++geom_boxplot()+scale_fill_manual(name = "Time", values = c("blue", "gold"))+ggtitle("Students' Plickers Quiz Results")+theme(plot.title = element_text(hjust = 0.5))
levels(long_quizes$Topic)
plot(post_scores$Score, post_scores$Pre)


#Tests (Quiz)
median(long_quizes$Percent[long_quizes$Topic == 'Statistics' & long_quizes$Group == 'Pre'])


wilcox.test(long_quizes$Score[long_quizes$Topic == 'Statistics' & long_quizes$Group=='Pre'], long_quizes$Score[long_quizes$Topic == 'Statistics' & long_quizes$Group=='Post'], paired = T)


wilcox.test(long_quizes$Score[long_quizes$Topic == 'Statistics' & long_quizes$Group=='Pre'], long_quizes$Score[long_quizes$Topic == 'Statistics' & long_quizes$Group=='Post'], paired = T)
wilcox.test(long_quizes$Score[long_quizes$Topic == 'Algebra' & long_quizes$Group=='Pre'], long_quizes$Score[long_quizes$Topic == 'Algebra' & long_quizes$Group=='Post'], paired = T)
wilcox.test(long_quizes$Score[long_quizes$Topic == 'Length, Area, Volume' & long_quizes$Group=='Pre'], long_quizes$Score[long_quizes$Topic == 'Length, Area, Volume' & long_quizes$Group=='Post'], paired = T)
wilcox.test(long_quizes$Score[long_quizes$Topic == 'Number' & long_quizes$Group=='Pre'], long_quizes$Score[long_quizes$Topic == 'Number' & long_quizes$Group=='Post'], paired = T)

t.test()
#Tests (Likert)

median(long_quizes$Percent[long_quizes$Topic == 'Statistics' & long_quizes$Group == 'Pre'])

wilcox.test(post_scores$Score, post_scores$Pre, data = post_scores, paired=T, conf.int = T, conf.level = 0.95)

wilcox.test(post_scores$Score[post_scores$Topic=='Statistics'], post_scores$Pre[post_scores$Topic=='Statistics'], data = post_scores, paired=T, conf.int = T, conf.level = 0.95)
post_scores$Score[post_scores$Topic=='Statistics']

wilcox.test(post_scores$Score[post_scores$Topic=='Statistics'], post_scores$Pre[post_scores$Topic=='Statistics'], data = post_scores, paired=T, conf.int = T, conf.level = 0.95)

wilcox.test(post_scores$Score[post_scores$Topic=='Algebra'], post_scores$Pre[post_scores$Topic=='Algebra'], data = post_scores, paired=T, conf.int = T, conf.level = 0.95)

wilcox.test(post_scores$Score[post_scores$Topic=='Length, Area, Volume'], post_scores$Pre[post_scores$Topic=='Length, Area, Volume'], data = post_scores, paired=T, conf.int = T, conf.level = 0.95)

wilcox.test(post_scores$Score[post_scores$Topic=='Numbers'], post_scores$Pre[post_scores$Topic=='Numbers'], data = post_scores, paired=T, conf.int = T, conf.level = 0.95)


wilcox.test(long_quizes$Score[long_quizes$Topic=='Statistics'], quiz_results$`Post-Score`[quiz_results$Topic=='Statistics'], data= summed_likert, paired=T)

wilcox.test(summed_likert$Summed[summed_likert$Group=='After' & summed_likert$Topic=='Statistics'],summed_likert$Summed[summed_likert$Group=='Before' & summed_likert$Topic=='Statistics'] , paired = T, greater = T)
wilcox.test(summed_likert$Summed[summed_likert$Group=='After' & summed_likert$Topic=='Algebra'],summed_likert$Summed[summed_likert$Group=='Before' & summed_likert$Topic=='Algebra'] , paired = T, greater = T)
wilcox.test(summed_likert$Summed[summed_likert$Group=='After' & summed_likert$Topic=='Length-Area-Volume'],summed_likert$Summed[summed_likert$Group=='Before' & summed_likert$Topic=='Length-Area-Volume'] , paired = T, greater = T)
wilcox.test(summed_likert$Summed[summed_likert$Group=='After' & summed_likert$Topic=='Numbers'],summed_likert$Summed[summed_likert$Group=='Before' & summed_likert$Topic=='Numbers'] , paired = T, greater = T)


wilcox.test()

wilcoxonPairedR(post_scores$Score, 
                post_scores$Pre)
#per topic

t.test(stats_end$Score, stats_first$Score, paired = T, alternative = 'greater')
t.test(alg_end$Score, alg_first$Score, paired = T, alternative = 'greater')
t.test(lav_end$Score, lav_first$Score, paired = T, alternative = 'greater')
t.test(num_end$Score, num_first$Score, paired = T, alternative = 'greater')


t.test(summed_likert$Summed[summed_likert$Group=='After' & summed_likert$Topic=='Statistics'],summed_likert$Summed[summed_likert$Group=='Before' & summed_likert$Topic=='Statistics'] , paired = T, greater = T)
t.test(summed_likert$Summed[summed_likert$Group=='After' & summed_likert$Topic=='Algebra'],summed_likert$Summed[summed_likert$Group=='Before' & summed_likert$Topic=='Algebra'] , paired = T, greater = T)
t.test(summed_likert$Summed[summed_likert$Group=='After' & summed_likert$Topic=='Length-Area-Volume'],summed_likert$Summed[summed_likert$Group=='Before' & summed_likert$Topic=='Length-Area-Volume'] , paired = T, greater = T)
t.test(summed_likert$Summed[summed_likert$Group=='After' & summed_likert$Topic=='Numbers'],summed_likert$Summed[summed_likert$Group=='Before' & summed_likert$Topic=='Numbers'] , paired = T, greater = T)


#overall
t.test(post_scores$Score, post_scores$Pre, paired = TRUE)


post_scores$changed_likert_group <- as.factor(post_scores$changed_likert_group)

post_scores$Pre_Likert_Group <- as.factor(post_scores$Pre_Likert_Group)
post_scores$Post_Likert_Group <- as.factor(post_scores$Post_Likert_Group)

str(post_scores)


hist(summed_likert$Summed)

#correlation
hist(post_scores$likert_change)
hist(summed_likert$Summed[summed_likert$Group=='Before'])
hist(summed_likert$Summed[summed_likert$Group=='After'])


cor(post_scores$Score, post_scores$likert_change/5, method = 'spearman')

plot(post_scores$likert_change~post_scores$Score)

ggplot(post_scores, aes(x=likert_change, y=Score, fill=Group))+geom_point()+scale_fill_manual(name = "Time", values = c("blue", "gold"))+ggtitle("Students' Plickers Quiz Results")+theme(plot.title = element_text(hjust = 0.5))

wilcox.test(Score~Group, data = long_quizes, paired=T) 

cor(post_scores$Score_change, post_scores$likert_change, method = 'spearman')





#ancova
ancova <- aov(Score~change_group2+Pre+Topic, data = post_scores)
summary(ancova)

plot(ancova)

print(LSD.test(ancova, trt=c('change_group2')))

#effect size
(mean(post_scores$Score)-mean(post_scores$Pre))/sd(post_scores$Score-post_scores$Pre)


hedges_g(Score~Group, data=long_quizes, paired = TRUE)

cohens_d(Score~Group, data=long_quizes,pooled_sd = TRUE, paired = TRUE)

wilcox.test(quiz_results$`Pre-Score`[quiz_results$Topic=='Statistics'], quiz_results$`Post-Score`[quiz_results$Topic=='Statistics'])
wilcox.test(quiz_results$`Pre-Score`[quiz_results$Topic=='Algebra'], quiz_results$`Post-Score`[quiz_results$Topic=='Statistics'])
wilcox.test(quiz_results$`Pre-Score`[quiz_results$Topic=='Length, Area, Volume'], quiz_results$`Post-Score`[quiz_results$Topic=='Statistics'])
wilcox.test(quiz_results$`Pre-Score`[quiz_results$Topic=='Numbers'], quiz_results$`Post-Score`[quiz_results$Topic=='Statistics'])


#cronbach's
stats_surveys <- as.data.frame(stats_surveys)

alpha(as.data.frame(stats_likert$Summed[stats_likert$Group=='Before']))

stats_likert[1:8, 1:4]

str(stats_surveys)
stats_surveys[] <- as.numeric(stats_surveys)
stats_surveys[, 1:8] <-  as.numeric(stats_surveys[,1:8])

stats_surveys <- lapply(stats_surveys, as.numeric)
stats_surveys[stats_surveys == 'Strongly Agree'] = 5
stats_surveys[stats_surveys == 'Agree'] = 4 
stats_surveys[stats_surveys == 'Neutral'] = 3
stats_surveys[stats_surveys == 'Disagree'] = 2 
stats_surveys[stats_surveys == 'Strongly Disagree'] = 1


cor(long_quizes$Score[long_quizes$Group=='Post']-long_quizes$Score[long_quizes$Group=='Pre'], summed_likert$Summed[summed_likert$Group=='After'], )

cor(long_quizes$Score[long_quizes$Group=='Post'], summed_likert$Summed[summed_likert$Group=='After']-summed_likert$Summed[summed_likert$Group=='Before'],)

long_quizes$Score[long_quizes$Group=='Post']
summed_likert$Summed[summed_likert$Group=='After']-summed_likert$Summed[summed_likert$Group=='Before']


levels(long_quizes$Topic)
str(long_quizes)
summed_likert$Summed[summed_likert$Group=='After']
long_quizes$Score[long_quizes$Group=='Post']

stats_likert$SummedNormal <- stats_likert$Summed+12
stats_likert$SummedAveraged <- stats_likert$SummedNormal/4

alg_likert$SummedNormal <- alg_likert$Summed+12
alg_likert$SummedAveraged <- alg_likert$SummedNormal/4

lav_likert$SummedNormal <- lav_likert$Summed+12
lav_likert$SummedAveraged <- lav_likert$SummedNormal/5

num_likert$SummedNormal <- num_likert$Summed+12
num_likert$SummedAveraged <- num_likert$SummedNormal/4

hist(stats_likert$SummedAveraged[9:16]-stats_likert$SummedAveraged[1:8])

t.test(stats_likert$SummedAveraged[1:8], stats_likert$SummedAveraged[9:16], paired = T)

cor(c(stats_likert$Summed_Avg[stats_likert$Group=='After'], alg_likert$Summed_Avg[alg_likert$Group=='After'], lav_likert$Summed_Avg[lav_likert$Group=='Before'], num_likert$Summed_Avg[num_likert$Group=='Before']))
     

change_in_likert <- c(stats_likert$Summed_Avg[stats_likert$Group=='After'], alg_likert$Summed_Avg[alg_likert$Group=='After'], lav_likert$Summed_Avg[lav_likert$Group=='After'], num_likert$Summed_Avg[num_likert$Group=='After'])-
  c(stats_likert$Summed_Avg[stats_likert$Group=='Before'], alg_likert$Summed_Avg[alg_likert$Group=='Before'], lav_likert$Summed_Avg[lav_likert$Group=='Before'], num_likert$Summed_Avg[num_likert$Group=='Before'])

postScores <- c(long_quizes$Percent[long_quizes$Topic=='Statistics' & long_quizes$Group=='Post'], long_quizes$Percent[long_quizes$Topic=='Algebra' & long_quizes$Group=='Post'], long_quizes$Percent[long_quizes$Topic=='Length, Area, Volume' & long_quizes$Group=='Post'], long_quizes$Percent[long_quizes$Topic=='Number' & long_quizes$Group=='Post'])

change_in_likert2 <- c(stats_likert$Summed[stats_likert$Group=='After'], alg_likert$Summed[alg_likert$Group=='After'], lav_likert$Summed[lav_likert$Group=='After'], num_likert$Summed[num_likert$Group=='After'])-
  c(stats_likert$Summed[stats_likert$Group=='Before'], alg_likert$Summed[alg_likert$Group=='Before'], lav_likert$Summed[lav_likert$Group=='Before'], num_likert$Summed[num_likert$Group=='Before'])


cor(postScores, change_in_likert, method = 'spearman')
plot(change_in_likert, postScores)
