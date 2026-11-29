How to run 

first you have to activate the virtual environment : .\.venv\Scripts\activate
second you have to run the backend : python main.py
third you have to run the frontend : npm run dev

wait for a while, when backend run then open localhost:3000 in your browser, then click on login and type username: admin and password: admin

After login, click on upload pdf, or paste youtube link in youtube section

we have already test it , this is working fine, i also show you the working in live demo

first you have a video link for that go on youtube then open any video copy their url and paste in the youtube section


it start downloading your video mp3 file to extract the trancript of that video via Wisper model which is already save in our project

 then after trancript is extracted from the video 

 then it convert the trancript in vector database 

 then after that it generate the summary of the trancript and then it store in the database

 then after it generate a quiz based on the trancript and summary of the video and then it store in the database 

 then we can chat with our video 

 if we ask any question it will answer you based on the trancript and summary of the video 

 and also save your chat in the database 

 if you logged out and logged in again then you can see your previous chats and quizzes 

 if you want to delete any chat or quiz then you can delete it by clicking on the delete button 

 this is our project 

 if you want to change anythig then you can change it 

We will go to main dashboard when downloading is complete we will see their a video is downloaded 

after that we have 3 option 
Chat In Video 
Generate a Summary of that Video
and trancription that get form youtube video 

Now video is processed we can see their in uploaded videos section 


we have 3 option with summarization
Short 
Medium 
Long 

and with this we have 3 option for quiz
Easy 
Medium
Hard 



this the end of damo video 

best regards
SAYAB ABBASI
