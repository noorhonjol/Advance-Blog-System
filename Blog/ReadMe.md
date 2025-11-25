Blog Project.
--
 * user authintication
 * celery as task queue’s ( for feeding blog from external api and background tasks )
 * post mangment add ,edit,delete post.
 * comment mengment.
 * rate limiting .
 * build api for this app using django rest framework to use it in other application .
 
 * Warning System :
     * if the user enter more then 3 bad words, will get a warning.
     * if the user got the third warning he will blocked from posting for 10 days.
     * prevernt the user from posting/editing if the user is blocked.
 * Tracking User Action & Limition System
    * The user can read only 3 posts a day.
    * If he enter the 4th post he should not view it.
    * the user can post 3 post a day only.
    * show the current vewing number for the post ( optinal ).
      
 * Like and subscribe system.
   * User can like/dislike/unlike posts.
   * User can subscribe/unsubscribe to user and get notify if the user post a new post.
   * If User is logged-in comment system should only have body and recive user name and email by the backend for the current user.
   * Blocked user can recive notifcations.
* ChatGPT integration:
   * User can generate new post by ChatGPT.
   * User can summarize any post by ChatGPT.
   * User can fix grammer/typo in his posts by ChatGPT.
   * User can search inside a post by ChatGPT ( optinal )
* Achievements and Badges:
   * Implement a system of achievements and badges for users based on their activities.
   * User must receive badges if:
     * The number of posts exceeded the powers of 10 (10, 100, 1000, .... ).
     * The number of likes on his posts exceeded the multiple of 100( 100, 200, 300).
     * the number of likes he did is the multiple of 500.
     * The number of logins as strikes by weeks.
 * Leaderboards:
   * Create leaderboards to showcase top contributors based on various metrics like the number of posts, likes received, or comments made
 * using redis cache for repeated requested data from database and optmize websites
 * using docker for dockerize different applications.
