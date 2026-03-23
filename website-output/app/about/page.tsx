'use client';

import { motion } from 'framer-motion';
import { ArrowRight, Users, Briefcase, Award, Star } from 'lucide-react';

export default function AboutPage() {
  return (
    <main className="flex flex-col min-h-screen bg-[#080808] text-[#ffffff]">
      <nav className="fixed top-0 left-0 right-0 flex justify-between items-center p-4 border-b border-[rgba(255,255,255,0.08)]">
        <ul className="flex items-center space-x-4">
          <li>
            <a href="#" className="text-[#9ca3af] hover:text-[#ffffff] transition duration-300">
              Services
            </a>
          </li>
          <li>
            <a href="#" className="text-[#9ca3af] hover:text-[#ffffff] transition duration-300">
              Pricing
            </a>
          </li>
          <li>
            <a href="#" className="text-[#9ca3af] hover:text-[#ffffff] transition duration-300">
              Blog
            </a>
          </li>
          <li>
            <a href="#" className="text-[#9ca3af] hover:text-[#ffffff] transition duration-300">
              About
            </a>
          </li>
          <li>
            <a href="#" className="text-[#9ca3af] hover:text-[#ffffff] transition duration-300">
              Contact
            </a>
          </li>
        </ul>
        <button className="bg-[#ffffff] text-[#000000] py-2 px-4 rounded-md hover:bg-[#cccccc] transition duration-300">
          Get Template
        </button>
      </nav>
      <section className="flex flex-col items-center justify-center h-screen pt-24">
        <h1 className="text-[40px] md:text-[56px] font-bold leading-tight text-center">
          Empowering AI Innovations
        </h1>
        <p className="text-[#9ca3af] text-lg text-center mt-4">
          Discover how our team is revolutionizing the AI landscape
        </p>
      </section>
      <section className="container mx-auto p-4 pt-6 md:p-6 lg:p-12 xl:p-24">
        <h2 className="text-[32px] font-bold leading-tight">
          Our Story
        </h2>
        <p className="text-lg text-[#9ca3af] mt-4">
          At VOIDAI, we believe that artificial intelligence has the power to transform industries and revolutionize the way we live and work. Our team of experts is dedicated to developing innovative AI solutions that make a real impact. With a strong focus on research and development, we're constantly pushing the boundaries of what's possible with AI.
        </p>
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
          className=" flex flex-col items-center justify-center mt-12"
        >
          <div className="flex items-center space-x-4">
            <div className="bg-[#0f172a] p-4 rounded-md">
              <div className="flex items-center space-x-2">
                <Users size={24} className="text-[#9ca3af]" />
                <span className="text-lg">100+</span>
              </div>
              <p className="text-[#9ca3af] text-lg mt-2">Team Members</p>
            </div>
            <div className="bg-[#0f172a] p-4 rounded-md">
              <div className="flex items-center space-x-2">
                <Briefcase size={24} className="text-[#9ca3af]" />
                <span className="text-lg">50+</span>
              </div>
              <p className="text-[#9ca3af] text-lg mt-2">Projects Completed</p>
            </div>
            <div className="bg-[#0f172a] p-4 rounded-md">
              <div className="flex items-center space-x-2">
                <Award size={24} className="text-[#9ca3af]" />
                <span className="text-lg">20+</span>
              </div>
              <p className="text-[#9ca3af] text-lg mt-2">Awards Won</p>
            </div>
          </div>
        </motion.div>
      </section>
      <section className="container mx-auto p-4 pt-6 md:p-6 lg:p-12 xl:p-24">
        <h2 className="text-[32px] font-bold leading-tight">
          Core Values
        </h2>
        <p className="text-lg text-[#9ca3af] mt-4">
          At VOIDAI, we're guided by a set of core values that shape our culture and inform our decisions. These values include:
        </p>
        <ul className="list-none mt-4">
          <li className="flex items-center space-x-2">
            <Star size={24} className="text-[#9ca3af]" />
            <span className="text-lg">Innovation</span>
          </li>
          <li className="flex items-center space-x-2 mt-2">
            <Star size={24} className="text-[#9ca3af]" />
            <span className="text-lg">Collaboration</span>
          </li>
          <li className="flex items-center space-x-2 mt-2">
            <Star size={24} className="text-[#9ca3af]" />
            <span className="text-lg">Excellence</span>
          </li>
        </ul>
      </section>
      <section className="container mx-auto p-4 pt-6 md:p-6 lg:p-12 xl:p-24">
        <h2 className="text-[32px] font-bold leading-tight">
          Meet Our Team
        </h2>
        <p className="text-lg text-[#9ca3af] mt-4">
          Our team is made up of talented individuals who are passionate about AI and dedicated to delivering exceptional results.
        </p>
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
          className="flex flex-col items-center justify-center mt-12"
        >
          <div className="flex items-center space-x-4">
            <div className="bg-[#0f172a] p-4 rounded-md">
              <img
                src="https://via.placeholder.com/100"
                alt="Team Member 1"
                className="w-full h-full object-cover rounded-md"
              />
              <h3 className="text-lg font-bold mt-2">John Doe</h3>
              <p className="text-[#9ca3af] text-lg mt-2">CEO</p>
            </div>
            <div className="bg-[#0f172a] p-4 rounded-md">
              <img
                src="https://via.placeholder.com/100"
                alt="Team Member 2"
                className="w-full h-full object-cover rounded-md"
              />
              <h3 className="text-lg font-bold mt-2">Jane Smith</h3>
              <p className="text-[#9ca3af] text-lg mt-2">CTO</p>
            </div>
            <div className="bg-[#0f172a] p-4 rounded-md">
              <img
                src="https://via.placeholder.com/100"
                alt="Team Member 3"
                className="w-full h-full object-cover rounded-md"
              />
              <h3 className="text-lg font-bold mt-2">Bob Johnson</h3>
              <p className="text-[#9ca3af] text-lg mt-2">CMO</p>
            </div>
          </div>
        </motion.div>
      </section>
    </main>
  );
}