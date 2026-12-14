library(scale)
plot(thing)
body(likert)[[c(7,3,3,4,4)]]<-quote(t <- apply(as.matrix(t), 2, FUN = function(x) {
  x/sum(x) * 100
}))
plot(likert(test, grouping = data$Survey))

plot(likert(alg_likert, grouping = alg_likert$Group))

levels(alg_likert$Group)
results <- likert(alg_likert[,1:4], grouping = alg_likert$Group)
plot(likert(alg_likert[,1:4], grouping = alg_likert$Group))
str(alg_likert)



testing<-as.data.frame(c(1,2,3,6,5,4))

posttesting1 <- c(2,2,4,3,4,4,4)
posttesting2 <- c(5,2,5,5,1,3,5)
posttesting3 <- c(5,5,5,5,1,5,5)
posttesting4 <- c(4,4,5,4,4,5,4)
posttesting5 <- c(4,5,5,4,2,5,5)
posttesting6 <- c(1,1,1,1,1,1,1)
posttesting7 <- c(5,5,5,5,5,5,5)
posttesting8 <- c(3,4,5,4,2,4,5)

pretesting1 <- c(2,3,4,4,2,3,4)
pretesting2 <- c(5,5,5,5,5,5,5)
pretesting3 <- c(4,4,4,4,1,4,4)
pretesting4 <- c(4,3,4,2,3,3,2)
pretesting5 <- c(4,3,3,3,2,3,2)
pretesting6 <- c(1,1,1,1,1,1,1)
pretesting7 <- c(2,4,3,2,2,1,1)
pretesting8 <- c(3,3,4,3,2,2,3)
  
testframe <- as.data.frame(list(posttesting1, posttesting2, posttesting3, posttesting4, posttesting5, posttesting6, posttesting7, posttesting8))
testframepost <- transpose(testframe)
testframepost$Group = "After"

testframe <- as.data.frame(list(pretesting1, pretesting2, pretesting3, pretesting4, pretesting5, pretesting6, pretesting7, pretesting8))                         
testframepre <- transpose(testframe)
testframepre$Group = "Before"

handout_likert <- testframepost
handout_likert <- rbind(handout_likert, testframepre)
colnames(handout_likert) = c("1. Anyone can be good at maths.", "2. I learn maths by listening.", "3. I learn maths by practicing.", "4. I learn maths by trying new ideas.", "5. I learn maths by working with friends.", "6. I like to share my ideas in class.", "7. My teacher's explanations help me.", "Group")
handout_likert$Student = c(1,2,3,4,5,6,7,8,1,2,3,4,5,6,7,8)
handout_likert$Group <- as.factor(handout_likert$Group)
levels(handout_likert$Group) = (c("After", "Before"))
handout_likert[handout_likert == 1] = 'Strongly Disagree'
handout_likert[handout_likert == 2] = 'Disagree'
handout_likert[handout_likert == 3] = 'Neutral'
handout_likert[handout_likert == 4] = 'Agree'
handout_likert[handout_likert == 5] = 'Strongly Agree'

for(i in colnames(handout_likert)[1:7]){
  handout_likert[[i]] <- as.factor(handout_likert[[i]])
  handout_likert[[i]] <- factor(handout_likert[[i]], levels=c('Strongly Disagree', 'Disagree','Neutral','Agree','Strongly Agree'))
}

plot(likert(handout_likert[1:7], grouping = handout_likert$Group)) +  theme(strip.text=element_text(size=15), axis.text = element_text(size=15))

results <- likert(handout_likert[1:7], grouping = handout_likert$Group)

likert.bar.plot(results) +  theme(strip.text=element_text(size=14), axis.text = element_text(size=12))


median(as.numeric(handout_likert$`1. Anyone can be good at maths.`[9:16]))
median(as.numeric(handout_likert$`1. Anyone can be good at maths.`[1:8]))

median(as.numeric(handout_likert$`2. I learn maths by listening.`[9:16]))
median(as.numeric(handout_likert$`2. I learn maths by listening.`[1:8]))

median(as.numeric(handout_likert$`3. I learn maths by practicing.`[9:16]))
median(as.numeric(handout_likert$`3. I learn maths by practicing.`[1:8]))

median(as.numeric(handout_likert$`4. I learn maths by trying new ideas.`[9:16]))
median(as.numeric(handout_likert$`4. I learn maths by trying new ideas.`[1:8]))

median(as.numeric(handout_likert$`5. I learn maths by working with friends.`[9:16]))
median(as.numeric(handout_likert$`5. I learn maths by working with friends.`[1:8]))

median(as.numeric(handout_likert$`6. I like to share my ideas in class.`[9:16]))
median(as.numeric(handout_likert$`6. I like to share my ideas in class.`[1:8]))

median(as.numeric(handout_likert$`7. My teacher's explanations help me.`[9:16]))
median(as.numeric(handout_likert$`7. My teacher's explanations help me.`[1:8]))

median(as.numeric(handout_likert[9:16]))
median(as.numeric(handout_likert[1:8]))

as.numeric(handout_likert$`1. Anyone can be good at maths.`[9:16])

pretest1<-as.numeric(num_likert$`1. Types of Numbers`[num_likert$Group=="Before"])
pretest2<-as.numeric(num_likert$`2. Order of Operations`[num_likert$Group=="Before"])
pretest3 <-as.numeric(num_likert$`3. Rational Numbers`[num_likert$Group=="Before"])
pretest4 <-as.numeric(num_likert$`4. Indices` [num_likert$Group=="Before"])

posttest1<-as.numeric(num_likert$`1. Types of Numbers`[num_likert$Group=="After"])
posttest2<-as.numeric(num_likert$`2. Order of Operations`[num_likert$Group=="After"])
posttest3 <-as.numeric(num_likert$`3. Rational Numbers`[num_likert$Group=="After"])
posttest4 <-as.numeric(num_likert$`4. Indices` [num_likert$Group=="After"])


num_pre<- as.data.frame(c(pretest1, pretest2, pretest3, pretest4))
num_post<- as.data.frame(c(posttest1,posttest2,posttest3,posttest4))
num_median<-cbind(num_pre, num_post)

wilcox.test(num_median$`c(pretest1, pretest2, pretest3, pretest4)`, num_median$`c(posttest1, posttest2, posttest3, posttest4)`, paired = T)
median(num_median$`c(pretest1, pretest2, pretest3, pretest4)`)
median(num_median$`c(posttest1, posttest2, posttest3, posttest4)`)

as.numeric(unlist(stats_likert[1:8,1:4]))
as.numeric(unlist(stats_likert[9:16,1:4]))
wilcox.test(num_median$`c(pretest1, pretest2, pretest3, pretest4)`, num_median$`c(posttest1, posttest2, posttest3, posttest4)`, paired = T)

wilcox.test(as.numeric(unlist(stats_likert[9:16,1:4])), as.numeric(unlist(stats_likert[1:8,1:4])), paired = T)
wilcox.test(stats_median$`c(pretest1, pretest2, pretest3, pretest4)`, stats_median$`c(posttest1, posttest2, posttest3, posttest4)`,paired = T)

wilcox.test(alg_median$`c(pretest1, pretest2, pretest3, pretest4)`, alg_median$`c(posttest1, posttest2, posttest3, posttest4)`,paired = T)

wilcox.test(lav_median$`c(pretest1, pretest2, pretest3, pretest4, pretest5)`, lav_median$`c(posttest1, posttest2, posttest3, posttest4, posttest5)`,paired = T)

wilcox.test(num_median$`c(pretest1, pretest2, pretest3, pretest4)`, num_median$`c(posttest1, posttest2, posttest3, posttest4)`,paired = T)

general1 <- c(handout_likert$`1. Anyone can be good at maths.`[1:8], handout_likert$`2. I learn maths by listening.`[1:8], handout_likert$`3. I learn maths by practicing.`[1:8], handout_likert$`4. I learn maths by trying new ideas.`[1:8], handout_likert$`5. I learn maths by working with friends.`[1:8], handout_likert$`6. I like to share my ideas in class.`[1:8], handout_likert$`7. My teacher's explanations help me.`[1:8])

general2 <- c(handout_likert$`1. Anyone can be good at maths.`[9:16], handout_likert$`2. I learn maths by listening.`[9:16], handout_likert$`3. I learn maths by practicing.`[9:16], handout_likert$`4. I learn maths by trying new ideas.`[9:16], handout_likert$`5. I learn maths by working with friends.`[9:16], handout_likert$`6. I like to share my ideas in class.`[9:16], handout_likert$`7. My teacher's explanations help me.`[9:16])

wilcox.test(general1,general2)
t.test( stats_likert$Summed_Avg[9:16], stats_likert$Summed_Avg[1:8], paired = T, alternative = 'greater')

t.test(alg_likert$Summed_Avg[9:16], alg_likert$Summed_Avg[1:8], paired = T, alternative = 'greater')

t.test( lav_likert$Summed_Avg[9:16], lav_likert$Summed_Avg[1:8],paired = T, alternative = 'greater')

t.test(num_likert$Summed_Avg[9:16], num_likert$Summed_Avg[1:8],  paired = T, alternative = 'greater')


mean(stats_likert$Summed_Avg[9:16])

mean(alg_likert$Summed_Avg[1:8])
mean(alg_likert$Summed_Avg[9:16])

mean(lav_likert$Summed_Avg[1:8])
mean(lav_likert$Summed_Avg[9:16])

mean(num_likert$Summed_Avg[1:8])
mean(num_likert$Summed_Avg[9:16])


t.test()
