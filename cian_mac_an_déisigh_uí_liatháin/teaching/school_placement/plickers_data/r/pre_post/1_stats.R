stats_surveys <- read.csv("/Users/seasta/Library/Mobile Documents/com~apple~CloudDocs/College/2020:2021/Education/ED411 - Final Year Symposium/Research Project/Plickers Data/1. Statistics/Surveys-Table 1.csv")

stats_surveys[stats_surveys == 'A'] = 'Strongly Agree'
stats_surveys[stats_surveys == 'B'] = 'Agree'
stats_surveys[stats_surveys == '-'] = 'Neutral'
stats_surveys[stats_surveys == 'C'] = 'Disagree'
stats_surveys[stats_surveys == 'D'] = 'Strongly Disagree'


names(stats_surveys) = stats_surveys[1,]
stats_surveys <- stats_surveys[-c(1,2,3),]

as.numeric(stats_likert[[1]])+as.numeric(stats_likert[[2]])
sumBy(stats_likert[1:4])

pre_stats = stats_surveys[,1:4]
post_stats = stats_surveys[,5:8]

stats_likert %>% 

for(i in colnames(pre_stats)){
  pre_stats[[i]] <- as.factor(pre_stats[[i]])
  pre_stats[[i]] <- factor(pre_stats[[i]], levels=c('Strongly Disagree', 'Disagree','Neutral','Agree','Strongly Agree'))
  post_stats[[i]] <- as.factor(post_stats[[i]])
  post_stats[[i]] <- factor(post_stats[[i]], levels=c('Strongly Disagree', 'Disagree','Neutral','Agree','Strongly Agree'))
}



pre_stats$Student <- c(1:8)
post_stats$Student <- c(1:8)
pre_stats$Group <- 'Before'
post_stats$Group <- 'After'

stats_likert <- rbind(pre_stats,post_stats)
stats_likert$Topic <- 'Statistics'

for(i in 1:nrow(stats_likert)) {
  likert_num <- sum(as.numeric(stats_likert[i,1:4]))
  stats_likert[i,'Summed'] <-  likert_num
}
stats_likert$Summed_Avg <- stats_likert$Summed/4



stats_likert$Group <- as.factor(stats_likert$Group)
levels(stats_likert$Group) = (c("After", "Before"))

names(stats_likert)[1:4] <- c("1. Summary Statistics", "2. Bar Charts", "3. Pie Charts", "4. Stem and Leaf Plots")
stats_likert_obj <- likert(stats_likert[,1:4], grouping = stats_likert$Group)

plot(stats_likert_obj)+ggtitle("I feel comfortable sharing my opinions about problems involving...")+theme(plot.title = element_text(hjust = 0.5))

summary(stats_likert)

plot(likert(stats_likert[stats_likert$Group=='Before',1:4]), group.order = names(stats_likert[1:4]))+ggtitle("I feel comfortable sharing my opinions about problems involving...")+theme(plot.title = element_text(hjust = 0.5))
plot(likert(stats_likert[stats_likert$Group=='After',1:4]), group.order = names(stats_likert[1:4]))+ggtitle("I feel comfortable sharing my opinions about problems involving...")+theme(plot.title = element_text(hjust = 0.5))

pretest1<-as.numeric(stats_likert$`1. Summary Statistics`[stats_likert$Group=="Before"])
pretest2<-as.numeric(stats_likert$`2. Bar Charts`[stats_likert$Group=="Before"])
pretest3 <-as.numeric(stats_likert$`3. Pie Charts`[stats_likert$Group=="Before"])
pretest4 <-as.numeric(stats_likert$`4. Stem and Leaf Plots`[stats_likert$Group=="Before"])

posttest1<-as.numeric(stats_likert$`1. Summary Statistics`[stats_likert$Group=="After"])
posttest2<-as.numeric(stats_likert$`2. Bar Charts`[stats_likert$Group=="After"])
posttest3 <-as.numeric(stats_likert$`3. Pie Charts`[stats_likert$Group=="After"])
posttest4 <-as.numeric(stats_likert$`4. Stem and Leaf Plots`[stats_likert$Group=="After"])


stats_pre<- as.data.frame(c(pretest1, pretest2, pretest3, pretest4))
stats_post<- as.data.frame(c(posttest1,posttest2,posttest3,posttest4))
stats_median<-cbind(stats_pre, stats_post)

median(stats_median$`c(pretest1, pretest2, pretest3, pretest4)`)
median(stats_median$`c(posttest1, posttest2, posttest3, posttest4)`)



diff.df <- data.frame(diff = stats_median$`c(posttest1, posttest2, posttest3, posttest4)` - stats_median$`c(pretest1, pretest2, pretest3, pretest4)`)
ggplot(diff.df, aes(x=diff)) + geom_histogram()


hist(stats_likert$Summed[stats_likert$Group=='After'] - stats_likert$Summed[stats_likert$Group=='Before'])


wilcox.test(stats_likert$Summed[stats_likert$Group=='Before'],stats_likert$Summed[stats_likert$Group=='After'],paired = T)

wilcox.test(stats_likert$)


median(stats_likert$`1. Summary Statistics`)

median(as.numeric(stats_likert$`1. Summary Statistics`[1:8]))
median(as.numeric(stats_likert$`1. Summary Statistics`[9:16]))

median(as.numeric(stats_likert$`2. Bar Charts`[1:8]))
median(as.numeric(stats_likert$`2. Bar Charts`[9:16]))

median(as.numeric(stats_likert$`3. Pie Charts`[1:8]))
median(as.numeric(stats_likert$`3. Pie Charts`[9:16]))

median(as.numeric(stats_likert$`4. Stem and Leaf Plots`[1:8]))
median(as.numeric(stats_likert$`4. Stem and Leaf Plots`[9:16]))

rowSums(as.numeric(stats_likert[1:4]))
median(stats_likert$Summed[stats_likert$Group=='Before'])
median(stats_likert$Summed[stats_likert$Group=='After'])





results <- likert(stats_likert[,1:4], grouping = stats_likert$Group)

likert.bar.plot(results,plot.percents=TRUE, centered=TRUE)+ggtitle("I feel comfortable sharing my opinions about problems involving...")+theme(plot.title = element_text(hjust = 0.5))

