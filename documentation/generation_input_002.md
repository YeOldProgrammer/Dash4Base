Use the following sequence of prompts to enhance the dash 4.0 project to include authentication for the multipage app

DASH App
  - Each page should be placed in the /pages directory
  - all pages of the app should have a common structure, common format to make for a good user experience.
  - To access the programs main logic, a user must login
  - user access
    - to login the user must make an account.
    - To create an account
      - the user must provide an e-mail address.
      - if the e-mail is in use send an e-mail that the account is being attempted to be used and a link to reset the password if this is valid.
      - if the e-mail is not in use
        - The application will then send the user an e-mail with a link to back to the application with a unique code (this will be logged for debugging) (this will ensure the user has a valid e-mail and is who they say they are and prevent people from stealing other peoples accounts)
        - when the user receives the e-mail and clicks on the link, the user will be prompted to provide a username and a password.
        - the username can not be in use
        - The password will need to be relatively strong
        - if the username is in use or the password is not string make the user try again displaying the reason why it was rejected.
        - when a valid username and strong password is provided save the user into the user database.   Use best practices to save the password or even better a hash to the password.
        - add environment variables to define the e-mail server to send e-mail from and variables for any other information that is needed to send e-mail.
        - place the e=mail logic in /utils/email_utils.py to minimize the amount of code in app.py
      - make sure to logic all user access events along with access information.
      - have as much as the code be in a dash page as possible.
    - each dash page should be able to be configured to not require a login or to require a login or to require a login with a specific role assigned to it.
  - a page should exist that is only accessible to users with the 'admin' role assigned.   This page will allow the admin to get information about access to the application
    - which users have access and what roles they have, last time they logged in, if they have a pending access request, what their e-mail address is.   Have an option to trigger a password reset for them.
    - Ideally this would call the same logic as the login logic and the cli logic to set/reset passwords.
    - There should be an option to assign a role to a user (ideally should use the same logic as the same CLI command)
    - See which users have the most usage on the site (not just logins)
  - a page should exist that allows each user to update information associated with their account
  - add environment variables to define the maximum number of failed logins in a 15 minute window
  - add environment variables to define the maximum number of failed logins in a 2 hour window, after which an admin will need to reset


- DB
  - a DB table to track user information, including
    - numeric user id
    - username
    - email
    - password (hashed)
    - roles
    - if a create request was sent
    - date created on
    - last login date
    - last password reset request sent date
    - last password reset success date
    - last failed login 
  - a DB table to user access information
    - numeric user id
    - username
    - ip_address
    - timestamp
    - endpoint access
    - if access was successful
  - place the DB models into the /utils/db_models.py
- Add a flask CLI to allow commands to be run
  - reset a users password
  - change the role assigned to a user

- project should use best security practicies