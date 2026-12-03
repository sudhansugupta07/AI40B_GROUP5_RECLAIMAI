
<!DOCTYPE html>
<html lang="en">

<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>ReclaimAI - Login</title>

    <style>

        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
            font-family: Arial, sans-serif;
        }

        body {
            background-color: #252525;
            min-height: 100vh;
            display: flex;
            justify-content: center;
            align-items: center;
        }

        .container {
            width: 93%;
            min-height: 650px;
            display: flex;
            background-color: #f3f7f8;
        }

        /* LEFT SECTION */

        .left {
            width: 47%;
            background: linear-gradient(135deg, #07515d, #15949a);
            display: flex;
            flex-direction: column;
            justify-content: center;
            align-items: center;
            color: white;
            text-align: center;
        }

        /* LOGO */

        .logo {
            width: 145px;
            height: 145px;
            background-color: #f69b45;
            border-radius: 50% 50% 50% 0;
            transform: rotate(-45deg);
            display: flex;
            justify-content: center;
            align-items: center;
            margin-bottom: 35px;
        }

        .check {
            width: 62px;
            height: 62px;
            background-color: white;
            border-radius: 50%;
            color: #15949a;
            font-size: 45px;
            font-weight: bold;
            transform: rotate(45deg);
            display: flex;
            justify-content: center;
            align-items: center;
        }

        /* BRAND NAME */

        .left h1 {
            font-size: 38px;
            margin-bottom: 18px;
        }

        .left h1 span {
            color: #f69b45;
        }

        .left p {
            font-size: 16px;
            line-height: 24px;
        }

        /* RIGHT SECTION */

        .right {
            width: 53%;
            display: flex;
            justify-content: center;
            align-items: center;
            background-color: #f3f7f8;
            padding: 30px;
        }

        /* LOGIN BOX */

        .login-box {
            width: 415px;
            background-color: white;
            padding: 27px;
            border-radius: 17px;
            border: 1px solid #e5e8eb;
        }

        /* LOGIN AND REGISTER TABS */

        .tabs {
            display: flex;
            background-color: #f1f2f5;
            border-radius: 30px;
            margin-bottom: 20px;
        }

        .tabs button {
            width: 50%;
            padding: 12px;
            border: none;
            border-radius: 30px;
            font-size: 14px;
            font-weight: bold;
            cursor: pointer;
            color: #687080;
            background-color: transparent;
        }

        .tabs .active {
            background-color: #08616e;
            color: white;
        }

        /* INPUT FIELDS */

        .input-group {
            margin-bottom: 17px;
        }

        .input-group label {
            display: block;
            font-size: 12px;
            color: #657080;
            margin-bottom: 6px;
        }

        .input-group input,
        .input-group select {
            width: 100%;
            padding: 11px;
            border: 1px solid #d5dbe1;
            border-radius: 9px;
            font-size: 13px;
            outline: none;
            background-color: white;
        }

        .input-group input:focus,
        .input-group select:focus {
            border-color: #08616e;
        }

        /* EXTRA LINKS */

        .links {
            display: flex;
            justify-content: space-between;
            margin: 30px 0 20px;
            font-size: 12px;
        }

        .links a {
            color: #086b78;
            text-decoration: none;
        }

        .links a:last-child {
            color: #657080;
        }

        /* LOGIN BUTTON */

        .login-btn {
            width: 100%;
            padding: 13px;
            background-color: #08616e;
            color: white;
            border: none;
            border-radius: 9px;
            font-size: 13px;
            font-weight: bold;
            cursor: pointer;
        }

        .login-btn:hover {
            background-color: #064c57;
        }

        /* FOOTER */

        .footer {
            text-align: center;
            font-size: 11px;
            color: #758092;
            margin-top: 25px;
        }

        /* RESPONSIVE DESIGN */

        @media (max-width: 750px) {

            body {
                padding: 15px 0;
            }

            .container {
                flex-direction: column;
                width: 95%;
            }

            .left,
            .right {
                width: 100%;
                padding: 35px 15px;
            }

            .login-box {
                width: 100%;
                max-width: 415px;
            }

        }

    </style>

</head>

<body>

    <div class="container">

        <!-- LEFT SECTION -->

        <div class="left">

            <div class="logo">
                <div class="check">✓</div>
            </div>

            <h1>Reclaim<span>AI</span></h1>

            <p>
                Connecting what is lost with<br>
                those who find it — intelligently.
            </p>

        </div>


        <!-- RIGHT SECTION -->

        <div class="right">

            <div class="login-box">

                <!-- LOGIN AND REGISTER -->

                <div class="tabs">

                    <button class="active">
                        Login
                    </button>

                    <button>
                        Register
                    </button>

                </div>


                <!-- EMAIL -->

                <div class="input-group">

                    <label>Email or phone</label>

                    <input type="text"
                    placeholder="student@college.edu.np">

                </div>


                <!-- PASSWORD -->

                <div class="input-group">

                    <label>Password</label>

                    <input type="password"
                    placeholder="Enter your password">

                </div>


                <!-- ROLE -->

                <div class="input-group">

                    <label>Role</label>

                    <select>

                        <option>Owner / Finder</option>

                        <option>Administrator</option>

                    </select>

                </div>


                <!-- EXTRA LINKS -->

                <div class="links">

                    <a href="#">
                        Forgot password?
                    </a>

                    <a href="#">
                        Verify email / phone
                    </a>

                </div>


                <!-- LOGIN BUTTON -->

                <button class="login-btn">
                    Log in securely
                </button>


                <!-- FOOTER -->

                <div class="footer">

                    Passwords hashed · OTP verification ·
                    Role-based access

                </div>

            </div>

        </div>

    </div>

</body>

</html>
