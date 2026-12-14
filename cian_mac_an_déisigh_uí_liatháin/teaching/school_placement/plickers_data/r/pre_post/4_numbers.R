num_surveys <- read.csv("/Users/seasta/Library/Mobile Documents/com~apple~CloudDocs/College/2020:2021/Education/ED411 - Final Year Symposium/Research Project/Plickers Data/4. Number/Surveys-Table 1.csv")

num_surveys[num_surveys == 'A'] = 'Strongly Agree'
num_surveys[num_surveys == 'B'] = 'Agree'
num_surveys[num_surveys == '-'] = 'Neutral'
num_surveys[num_surveys == 'C'] = 'Disagree'
num_surveys[num_surveys == 'D'] = 'Strongly Disagree'

names(num_surveys) = num_surveys[1,]
num_surveys <- num_surveys[-c(1,2,3),]


pre_num = num_surveys[,1:4]
post_num = num_surveys[,5:8]


for(i in colnames(pre_num)){
  pre_num[[i]] <- as.factor(pre_num[[i]])
  pre_num[[i]] <- factor(pre_num[[i]], levels=c('Strongly Disagree', 'Disagree','Neutral','Agree','Strongly Agree'))
  post_num[[i]] <- as.factor(post_num[[i]])
  post_num[[i]] <- factor(post_num[[i]], levels=c('Strongly Disagree', 'Disagree','Neutral','Agree','Strongly Agree'))
}

wilcox.test(num_likert[1:4,1:4],num_likert[1:4,5:8])
pre_num$Student <- c(1:8)
post_num$Student <- c(1:8)
pre_num$Group <- 'Before'
post_num$Group <- 'After'

num_likert <- rbind(pre_num,post_num)
num_likert$Topic <- 'Numbers'

for(i in 1:nrow(num_likert)) {
  likert_num <- sum(as.numeric(num_likert[i,1:4])-3)
  num_likert[i,'Summed'] <-  likert_num
}


plot(likert(num_likert[num_likert$Group=='Before',1:4]))+ggtitle("I feel comfortable sharing my opinions about problems involving...")+theme(plot.title = element_text(hjust = 0.5))
plot(likert(num_likert[num_likert$Group=='After',1:4]))+ggtitle("I feel comfortable sharing my opinions about problems involving...")+theme(plot.title = element_text(hjust = 0.5))



num_likert$Group <- as.factor(num_likert$Group)

names(num_likert)[1:4] <- c("1. Types of Numbers", "2. Order of Operations", "3. Rational Numbers", "4. Indices")
num_likert_obj <- likert(num_likert[,1:4], grouping = num_likert$Group)

plot(num_likert_obj)+ggtitle("I feel comfortable sharing my opinions about problems involving...")+theme(plot.title = element_text(hjust = 0.5))

as.numeric(num_likert[1:4,][num_likert$Group=="Before"])


as.numeric(pre_num)

wilcox_num <- c()
for(i in colnames(num_likert)[1:4]){
  wilcox_num <- ras.numeric(num_likert[[i]] )
}

median(as.numeric(num_likert$`1. Types of Numbers`[1:8]))
median(as.numeric(num_likert$`1. Types of Numbers`[9:16]))

median(as.numeric(num_likert$`2. Order of Operations`[1:8]))
median(as.numeric(num_likert$`2. Order of Operations`[9:16]))

median(as.numeric(num_likert$`3. Rational Numbers`[1:8]))
median(as.numeric(num_likert$`3. Rational Numbers`[9:16]))

median(as.numeric(num_likert$`4. Indices`[1:8]))
median(as.numeric(num_likert$`4. Indices`[9:16]))




results <- likert(num_likert[,1:4], grouping = num_likert$Group)

likert.bar.plot(results,plot.percents=TRUE, centered=TRUE)+ggtitle("I feel comfortable sharing my opinions about problems involving...")+theme(plot.title = element_text(hjust = 0.5))

for(i in 1:nrow(num_likert)) {
  likert_num <- sum(as.numeric(num_likert[i,1:4]))
  num_likert[i,'Summed'] <-  likert_num
}
num_likert$Summed_Avg <- num_likert$Summed/4

