import React from "react";
import "../styles/Header.css";
import bgwoman from "../assets/images/bg-woman.jpg";

const Header = () => {
    return (
        <header className="header">
            <div className="header-background">
                <img src={bgwoman} alt="Background woman" className="header-bg"/>
            </div>
            <div className="header-content">
                <h1>Welcome to Our Website!</h1>
                <p>This is a simple website template using React and React Router.</p>
                <button>Start Buying</button>
            </div>
        </header>
    )
}

export default Header;
