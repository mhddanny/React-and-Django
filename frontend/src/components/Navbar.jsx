import React from "react";
import {Link} from "react-router-dom";
import logo from "../assets/images/logo.png";
import '../styles/Navbar.css';

function Navbar() {
    return (
        <nav className="navbar">
            <Link to="/" className="navbar-logo-link">
                <img src={logo} alt="Logo" className="navbar-logo"/>
            </Link>
            <ul className="navbar-menu-left">
                <li>
                    <Link to="/why">Why Us?</Link>
                </li>
                <li>
                    <Link to="/about">About</Link>
                </li>
                <li>
                    <Link to="/contact">Contact</Link>
                </li>
            </ul>
            <ul className="navbar-menu-right">
                <li>
                    <Link to="/logout" className="button-link">Logout</Link>
                </li>
                <li>
                    <Link to="/login" className="button-link-login">Login</Link>
                </li>
                <li>
                    <Link to="/register" className="button-link">Register</Link>
                </li>
            </ul>
        </nav>
    );
}

export default Navbar;