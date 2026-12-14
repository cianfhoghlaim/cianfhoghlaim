alg_surveys <- read.csv("/Users/seasta/Library/Mobile Documents/com~apple~CloudDocs/College/2020:2021/Education/ED411 - Final Year Symposium/Research Project/Plickers Data/2. Algebra/Surveys-Table 1.csv")

alg_surveys[alg_surveys == 'A'] = 'Strongly Agree'
alg_surveys[alg_surveys == 'B'] = 'Agree'
alg_surveys[alg_surveys == '-'] = 'Neutral'
alg_surveys[alg_surveys == 'C'] = 'Disagree'
alg_surveys[alg_surveys == 'D'] = 'Strongly Disagree'

names(alg_surveys) = alg_surveys[1,]
alg_surveys <- alg_surveys[-c(1,2,3),]


pre_alg = alg_surveys[,1:4]
post_alg = alg_surveys[,5:8]


for(i in colnames(pre_alg)){
  pre_alg[[i]] <- as.factor(pre_alg[[i]])
  pre_alg[[i]] <- factor(pre_alg[[i]], levels=c('Strongly Disagree', 'Disagree','Neutral','Agree','Strongly Agree'))
  post_alg[[i]] <- as.factor(post_alg[[i]])
  post_alg[[i]] <- factor(post_alg[[i]], levels=c('Strongly Disagree', 'Disagree','Neutral','Agree','Strongly Agree'))
}

pre_alg$Student <- c(1:8)
post_alg$Student <- c(1:8)
pre_alg$Group <- 'Before'
post_alg$Group <- 'After'

alg_likert <- rbind(pre_alg,post_alg)
alg_likert$Topic <- 'Algebra'

for(i in 1:nrow(alg_likert)) {
  likert_num <- sum(as.numeric(alg_likert[i,1:4])-3)
  alg_likert[i,'Summed'] <-  likert_num
}

alg_likert$Group <- as.factor(alg_likert$Group)
levels(alg_likert$Group) = (c("After", "Before"))
names(alg_likert)[1:4] <- c("1. Variables", "2. Expressions", "3. Linear Equations", "4. Inequalities")
results <- likert(alg_likert[,1:4], grouping = alg_likert$Group)

likert.bar.plot(results,plot.percents=TRUE, centered=TRUE)+ggtitle("I feel comfortable sharing my opinions about problems involving...")+theme(plot.title = element_text(hjust = 0.5))

likert.bar.plot(results)
plot(likert(alg_likert[alg_likert$Group=='Before',1:4], plot.percents=TRUE), group.order = names(alg_likert[1:4]))+ggtitle("I feel comfortable sharing my opinions about problems involving...")+theme(plot.title = element_text(hjust = 0.5))
plot(likert(alg_likert[alg_likert$Group=='After',1:4]), group.order = names(alg_likert[1:4]))+ggtitle("I feel comfortable sharing my opinions about problems involving...")+theme(plot.title = element_text(hjust = 0.5))



names(alg_likert[1:4])

tes <- alg_likert

names(tes)[1:4] <- c("1. Variables", "2. Expressions", "3. Linear Equations", "4. Inequalities")
names(tes[1:4])

pretest1<-as.numeric(alg_likert$`1. Variables`[alg_likert$Group=="Before"])
pretest2<-as.numeric(alg_likert$`2. Expressions`[alg_likert$Group=="Before"])
pretest3 <-as.numeric(alg_likert$`3. Linear Equations`[alg_likert$Group=="Before"])
pretest4 <-as.numeric(alg_likert$`4. Inequalities`[alg_likert$Group=="Before"])

posttest1<-as.numeric(alg_likert$`1. Variables`[alg_likert$Group=="After"])
posttest2<-as.numeric(alg_likert$`2. Expressions`[alg_likert$Group=="After"])
posttest3 <-as.numeric(alg_likert$`3. Linear Equations`[alg_likert$Group=="After"])
posttest4 <-as.numeric(alg_likert$`4. Inequalities`[alg_likert$Group=="After"])


alg_pre<- as.data.frame(c(pretest1, pretest2, pretest3, pretest4))
alg_post<- as.data.frame(c(posttest1,posttest2,posttest3,posttest4))
alg_median<-cbind(alg_pre, alg_post)

wilcox.test(alg_median$`c(pretest1, pretest2, pretest3, pretest4)`, alg_median$`c(posttest1, posttest2, posttest3, posttest4)`, paired = T)

median(alg_likert$Summed[1:4])
median(alg_likert$Summed[5:8])

median(alg_median$`c(pretest1, pretest2, pretest3, pretest4)`)
median(alg_median$`c(posttest1, posttest2, posttest3, posttest4)`)
mean(alg_median$`c(pretest1, pretest2, pretest3, pretest4)`)
mean(alg_median$`c(posttest1, posttest2, posttest3, posttest4)`)

median(as.numeric(alg_likert$`1. Variables`[1:8]))
median(as.numeric(alg_likert$`1. Variables`[9:16]))

median(as.numeric(alg_likert$`2. Expressions`[1:8]))
median(as.numeric(alg_likert$`2. Expressions`[9:16]))

median(as.numeric(alg_likert$`3. Linear Equations`[1:8]))
median(as.numeric(alg_likert$`3. Linear Equations`[9:16]))

median(as.numeric(alg_likert$`4. Inequalities`[1:8]))
median(as.numeric(alg_likert$`4. Inequalities`[9:16]))


wilcox.test(alg_likert$Summed[alg_likert$Group=='Before'],alg_likert$Summed[alg_likert$Group=='After'],paired = T)

for(i in 1:nrow(alg_likert)) {
  likert_num <- sum(as.numeric(alg_likert[i,1:4]))
  alg_likert[i,'Summed'] <-  likert_num
}
alg_likert$Summed_Avg <- alg_likert$Summed/4
